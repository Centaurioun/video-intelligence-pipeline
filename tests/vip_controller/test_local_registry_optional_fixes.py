"""Deterministic regression tests for local_registry Phase 3 correctness fixes.

Note on Git execution:
Tests that exercise Git metadata preflight (`observe_git_worktree`) use explicit
`monkeypatch` simulation of `subprocess.check_output` so that concurrency and
transaction boundaries are verified deterministically without requiring a host
`git` binary.
"""

from collections.abc import Callable
import gc
from pathlib import Path
import sqlite3
import subprocess
import threading
from typing import Any

import pytest

from scripts.vip_controller.local_registry import (
    Registry,
    open_registry,
    resolve_registry_path,
)

OBSERVED_UTC = "2026-11-17T10:11:12Z"
OBSERVED_UTC_LATER = "2026-11-17T10:12:00Z"


class _ConnectionProxy:
    """Transparent sqlite3.Connection proxy that fires a hook after matching SQL."""

    def __init__(
        self,
        db: sqlite3.Connection,
        on_after_execute: Callable[[sqlite3.Connection, str], None],
    ) -> None:
        object.__setattr__(self, "_db", db)
        object.__setattr__(self, "_on_after_execute", on_after_execute)

    def execute(self, sql: str, parameters: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        db: sqlite3.Connection = object.__getattribute__(self, "_db")
        hook = object.__getattribute__(self, "_on_after_execute")
        cursor = db.execute(sql, parameters) if parameters else db.execute(sql)
        hook(db, sql)
        return cursor

    def executescript(self, sql_script: str) -> sqlite3.Cursor:
        return object.__getattribute__(self, "_db").executescript(sql_script)

    def close(self) -> None:
        object.__getattribute__(self, "_db").close()

    def __enter__(self) -> "_ConnectionProxy":
        object.__getattribute__(self, "_db").__enter__()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> Any:
        return object.__getattribute__(self, "_db").__exit__(exc_type, exc_val, exc_tb)

    def __getattr__(self, name: str) -> Any:
        return getattr(object.__getattribute__(self, "_db"), name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(object.__getattribute__(self, "_db"), name, value)


def _holds_write_lock(db_path: Path) -> bool:
    """Deterministically probe whether another connection holds BEGIN IMMEDIATE."""
    probe = sqlite3.connect(db_path, timeout=0.01, isolation_level=None)
    try:
        probe.execute("BEGIN IMMEDIATE")
        probe.execute("ROLLBACK")
        return False
    except sqlite3.OperationalError:
        return True
    finally:
        probe.close()


def _install_one_shot_query_barrier(
    registry: Registry,
    sql_substring: str,
    contender_fn: Callable[[threading.Event], None],
) -> tuple[dict[str, Any], Callable[[], None]]:
    """Run contender_fn on a second thread at the exact moment sql_substring executes."""
    state: dict[str, Any] = {"fired": False, "locked_during_read": None, "contender_error": None}
    read_reached = threading.Event()
    contender_ready = threading.Event()
    contender_done = threading.Event()
    orig_connect = registry._connect

    def _worker() -> None:
        read_reached.wait(timeout=5.0)
        try:
            contender_fn(contender_ready)
        except BaseException as exc:  # noqa: BLE001
            state["contender_error"] = exc
        finally:
            contender_ready.set()
            contender_done.set()

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    def _on_after_execute(_db: sqlite3.Connection, sql: str) -> None:
        if state["fired"] or sql_substring not in sql:
            return
        state["fired"] = True
        locked = _holds_write_lock(registry.path)
        state["locked_during_read"] = locked
        read_reached.set()
        if locked:
            contender_ready.wait(timeout=5.0)
        else:
            contender_done.wait(timeout=5.0)

    def _proxied_connect() -> Any:
        return _ConnectionProxy(orig_connect(), _on_after_execute)

    registry._connect = _proxied_connect  # type: ignore[method-assign]
    return state, lambda: thread.join(timeout=5.0)


def _simulate_git_worktree_commands(
    monkeypatch: pytest.MonkeyPatch,
    worktree_path: Path,
    common_dir: Path,
    branch: str | None,
    head: str,
) -> None:
    """Simulate Git rev-parse and symbolic-ref metadata checks deterministically."""
    resolved_wt = str(worktree_path.resolve(strict=True))
    resolved_common = str(common_dir.resolve(strict=True))

    def _fake_check_output(cmd: list[str], **_kwargs: Any) -> str:
        if "symbolic-ref" in cmd:
            if branch is None:
                raise subprocess.CalledProcessError(1, cmd)
            return f"{branch}\n"
        if "--git-common-dir" in cmd:
            return f"{resolved_wt}\n{resolved_common}\n{head}\n"
        if "--show-toplevel" in cmd:
            return f"{resolved_wt}\n"
        raise AssertionError(f"unexpected git command: {cmd}")

    monkeypatch.setattr(subprocess, "check_output", _fake_check_output)


def _open_two_repo_registries(tmp_path: Path) -> tuple[Path, Path, Path]:
    db_path = tmp_path / "registry.sqlite3"
    common1 = tmp_path / "repo1" / ".git"
    common2 = tmp_path / "repo2" / ".git"
    common1.mkdir(parents=True)
    common2.mkdir(parents=True)
    seed = open_registry(db_path)
    seed.bind_repository("repo-1", common1, "origin-1", common1.parent)
    seed.bind_repository("repo-2", common2, "origin-2", common2.parent)
    return db_path, common1, common2


def test_observe_git_worktree_holds_write_lock_during_lookup_and_preserves_admin_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path, common1, _ = _open_two_repo_registries(tmp_path)
    worker = tmp_path / "worker"
    worker.mkdir()
    head = "a" * 40
    _simulate_git_worktree_commands(monkeypatch, worker, common1, "refs/heads/worker", head)

    reg1 = open_registry(db_path)
    reg1.source_binding = "repo-1"

    def _contender(ready: threading.Event) -> None:
        reg2 = open_registry(db_path)
        reg2.source_binding = "repo-1"
        ready.set()
        reg2.bind_worktree(
            "thread-admin", worker, common1, "refs/heads/worker", head, head, False,
            observed_utc=OBSERVED_UTC, repo_id="repo-1",
        )
        with sqlite3.connect(db_path) as db:
            db.execute("UPDATE worktrees SET kind='ADMIN', status='PRESENT_DIRTY_PRESERVED'")
            db.commit()
        db.close()

    state, join_contender = _install_one_shot_query_barrier(
        reg1, "FROM worktrees WHERE absolute_canonical_path=?", _contender,
    )
    reg1.observe_git_worktree(worker, common1, "refs/heads/worker", head, "git", OBSERVED_UTC)
    join_contender()

    assert state["contender_error"] is None
    assert state["locked_during_read"] is True
    row = open_registry(db_path).inventory()[0]
    assert (row["kind"], row["status"]) == ("ADMIN", "PRESENT_DIRTY_PRESERVED")


def test_observe_git_worktree_concurrent_cross_repo_bind_raises_value_error_not_integrity_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path, common1, common2 = _open_two_repo_registries(tmp_path)
    worker = tmp_path / "shared-checkout"
    worker.mkdir()
    head = "b" * 40
    _simulate_git_worktree_commands(monkeypatch, worker, common1, "refs/heads/main", head)

    reg1 = open_registry(db_path)
    reg1.source_binding = "repo-1"

    def _contender(ready: threading.Event) -> None:
        reg2 = open_registry(db_path)
        reg2.source_binding = "repo-2"
        ready.set()
        reg2.bind_worktree(
            "thread-r2", worker, common2, "refs/heads/main", None, head, False,
            observed_utc=OBSERVED_UTC_LATER, repo_id="repo-2",
        )

    state, join_contender = _install_one_shot_query_barrier(
        reg1, "FROM worktrees WHERE absolute_canonical_path=?", _contender,
    )
    reg1.observe_git_worktree(worker, common1, "refs/heads/main", head, "git", OBSERVED_UTC)
    join_contender()

    assert state["locked_during_read"] is True
    assert isinstance(state["contender_error"], ValueError)
    assert "already bound to another repository" in str(state["contender_error"])


def test_bind_worktree_concurrent_cross_repo_bind_serializes_with_value_error(
    tmp_path: Path,
) -> None:
    db_path, common1, common2 = _open_two_repo_registries(tmp_path)
    shared = tmp_path / "shared-worktree"
    shared.mkdir()

    reg1 = open_registry(db_path)
    reg1.source_binding = "repo-1"

    def _contender(ready: threading.Event) -> None:
        reg2 = open_registry(db_path)
        reg2.source_binding = "repo-2"
        ready.set()
        reg2.bind_worktree(
            "thread-2", shared, common2, "worker", None, None, False,
            observed_utc=OBSERVED_UTC_LATER, repo_id="repo-2",
        )

    state, join_contender = _install_one_shot_query_barrier(
        reg1, "FROM worktrees WHERE absolute_canonical_path=?", _contender,
    )
    reg1.bind_worktree(
        "thread-1", shared, common1, "worker", None, None, False,
        observed_utc=OBSERVED_UTC, repo_id="repo-1",
    )
    join_contender()

    assert state["locked_during_read"] is True
    assert isinstance(state["contender_error"], ValueError)
    assert "already bound to another repository" in str(state["contender_error"])


def test_plan_remove_completed_serializes_concurrent_conflicting_plan_ids(
    tmp_path: Path,
) -> None:
    db_path, common1, _ = _open_two_repo_registries(tmp_path)
    w1, w2 = tmp_path / "w1", tmp_path / "w2"
    w1.mkdir()
    w2.mkdir()
    seed = open_registry(db_path)
    seed.source_binding = "repo-1"
    seed.bind_worktree("t-1", w1, common1, "b1", None, "h1", False, observed_utc=OBSERVED_UTC)
    seed.bind_worktree("t-2", w2, common1, "b2", None, "h2", False, observed_utc=OBSERVED_UTC)
    with sqlite3.connect(db_path) as db:
        db.execute("UPDATE worktrees SET status='COMPLETED' WHERE absolute_canonical_path=?", (str(w1),))
        db.commit()
    db.close()

    reg1 = open_registry(db_path)
    reg1.source_binding = "repo-1"

    def _contender(ready: threading.Event) -> None:
        reg2 = open_registry(db_path)
        reg2.source_binding = "repo-1"
        ready.set()
        with sqlite3.connect(db_path) as db:
            db.execute("UPDATE worktrees SET status='COMPLETED' WHERE absolute_canonical_path=?", (str(w2),))
            db.commit()
        db.close()
        reg2.plan_remove_completed("plan-atomic", OBSERVED_UTC_LATER)

    state, join_contender = _install_one_shot_query_barrier(
        reg1, "WHERE event_type='WORKTREE_REMOVAL_PLAN'", _contender,
    )
    first_plan = reg1.plan_remove_completed("plan-atomic", OBSERVED_UTC)
    join_contender()

    assert len(first_plan) == 1
    assert state["locked_during_read"] is True
    assert isinstance(state["contender_error"], ValueError)
    assert "different candidate set" in str(state["contender_error"])
    with sqlite3.connect(db_path) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM events WHERE event_type='WORKTREE_REMOVAL_PLAN' AND object_key='plan-atomic'"
        ).fetchone()[0]
    assert count == 1


def test_admin_lease_handles_fractional_seconds_timezone_offsets_and_naive_rejection(
    tmp_path: Path,
) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    token1 = registry.acquire_admin_lease(
        "cleanup", "owner-1", "2026-11-17T10:05:00Z", "2026-11-17T10:05:00.500Z",
    )
    assert token1 == 1

    # At 10:05:00Z (500ms before expiry), another owner must be refused even though '.' < 'Z' in ASCII.
    with pytest.raises(RuntimeError, match="leased by another owner"):
        registry.acquire_admin_lease(
            "cleanup", "owner-2", "2026-11-17T10:05:00Z", "2026-11-17T10:06:00Z",
        )

    # Equivalent +03:00 offset before 10:05:00.500Z must also be refused.
    with pytest.raises(RuntimeError, match="leased by another owner"):
        registry.acquire_admin_lease(
            "cleanup", "owner-2", "2026-11-17T13:05:00.250+03:00", "2026-11-17T13:06:00+03:00",
        )

    # At exact expiry expressed with +03:00 offset, takeover succeeds and advances fencing token.
    token2 = registry.acquire_admin_lease(
        "cleanup", "owner-2", "2026-11-17T13:05:00.500+03:00", "2026-11-17T13:06:00+03:00",
    )
    assert token2 == 2

    # Naive timestamps without timezone offset must be rejected.
    with pytest.raises(ValueError, match="admin lease is invalid"):
        registry.acquire_admin_lease(
            "cleanup", "owner-2", "2026-11-17T10:07:00", "2026-11-17T10:08:00",
        )


def test_resolve_registry_path_rejects_configured_symlinks_while_allowing_shared_os_root_symlinks(
    tmp_path: Path,
) -> None:
    real_root = tmp_path / "private_var"
    common = real_root / "repo" / ".git"
    (common / "vip-local").mkdir(parents=True)
    expected = common / "vip-local" / "registry.sqlite3"
    expected.touch()

    file_link = tmp_path / "direct-link.sqlite3"
    file_link.symlink_to(expected)
    with pytest.raises(ValueError, match="may not traverse symlinks"):
        resolve_registry_path(common, configured_path=file_link)

    dir_link = tmp_path / "vip-local-link"
    dir_link.symlink_to(common / "vip-local")
    with pytest.raises(ValueError, match="may not traverse symlinks"):
        resolve_registry_path(common, configured_path=dir_link / "registry.sqlite3")

    # Simulate macOS /var -> /private/var alias above admin_git_common_dir
    os_alias = tmp_path / "var_alias"
    os_alias.symlink_to(real_root)
    aliased_common = os_alias / "repo" / ".git"
    aliased_configured = aliased_common / "vip-local" / "registry.sqlite3"
    assert resolve_registry_path(aliased_common, configured_path=aliased_configured) == expected

    with pytest.raises(ValueError, match="does not match"):
        resolve_registry_path(common, configured_path=tmp_path / "elsewhere.sqlite3")


def test_connection_context_closes_deterministically_and_guards_auto_rolled_back_integrity_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")

    with registry._connect() as conn:
        assert conn.execute("SELECT 1").fetchone()[0] == 1
    with pytest.raises(sqlite3.ProgrammingError):
        conn.execute("SELECT 1")

    # Simulate an IntegrityError where SQLite has already exited the transaction (in_transaction == False).
    def _auto_rollback_upsert(db: sqlite3.Connection, _values: dict[str, Any]) -> None:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise sqlite3.IntegrityError("simulated ON CONFLICT ROLLBACK integrity failure")

    monkeypatch.setattr(registry, "_upsert_thread", _auto_rollback_upsert)
    retained_errors: list[Exception] = []
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        fd_dir = Path("/proc/self/fd")
        fds_before = len(list(fd_dir.iterdir())) if fd_dir.is_dir() else None
        for idx in range(40):
            try:
                registry.bind_native_thread(
                    f"t-{idx}", f"n-{idx}", None, "codex", "test", observed_utc=OBSERVED_UTC,
                )
            except ValueError as exc:
                assert str(exc) == "native thread id already bound"
                retained_errors.append(exc)
        assert len(retained_errors) == 40
        if fds_before is not None:
            fds_after = len(list(fd_dir.iterdir()))
            assert fds_after <= fds_before + 2
    finally:
        retained_errors.clear()
        if gc_was_enabled:
            gc.enable()

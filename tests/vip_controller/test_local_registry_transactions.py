"""Characterization tests for Registry transaction and worktree methods."""

import sqlite3
import subprocess
import threading
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import Registry, open_registry

OBSERVED_UTC = "2026-11-17T10:11:12Z"
OBSERVED_UTC_LATER = "2026-11-17T10:12:00Z"


def _init_git_repo(repo_dir: Path) -> tuple[Path, str]:
    subprocess.run(["git", "init", "-q", str(repo_dir)], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "registry@example.invalid"], check=True)
    (repo_dir / "README.md").write_text("synthetic\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo_dir), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        text=True,
    ).strip())
    head = subprocess.check_output(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True).strip()
    return common, head


def _open_bound_registry(tmp_path: Path) -> tuple[Registry, Path]:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    return registry, common


def _bind_second_repo(registry: Registry, tmp_path: Path) -> Path:
    other_common = tmp_path / "other" / ".git"
    other_common.mkdir(parents=True)
    registry.bind_repository("repo-2", other_common, "origin-2", other_common.parent)
    return other_common


def _count_rows(registry: Registry, table: str) -> int:
    with registry._connect() as db:
        return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_bind_worktree_rejects_missing_source_binding(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    with pytest.raises(ValueError, match="source binding is required"):
        registry.bind_worktree(
            "worker-1", candidate, tmp_path / "repo/.git", "worker", None, None, False,
            observed_utc=OBSERVED_UTC,
        )


def test_bind_worktree_rejects_symlink_before_repo_conflict(tmp_path: Path) -> None:
    registry, common = _open_bound_registry(tmp_path)
    other_common = _bind_second_repo(registry, tmp_path)
    target = tmp_path / "worker-real"
    target.mkdir()
    registry.bind_worktree(
        "worker-1", target, other_common, "worker", None, None, False,
        observed_utc=OBSERVED_UTC, repo_id="repo-2",
    )
    link = tmp_path / "worker-link"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="worktree path may not be a symlink"):
        registry.bind_worktree(
            "worker-2", link, common, "worker", None, None, False,
            observed_utc=OBSERVED_UTC_LATER, repo_id="repo-1",
        )


def test_bind_worktree_rejects_path_bound_to_another_repo(tmp_path: Path) -> None:
    registry, common = _open_bound_registry(tmp_path)
    other_common = _bind_second_repo(registry, tmp_path)
    worker = tmp_path / "shared-worker"
    worker.mkdir()
    registry.bind_worktree(
        "worker-1", worker, other_common, "worker", None, None, False,
        observed_utc=OBSERVED_UTC, repo_id="repo-2",
    )
    with pytest.raises(ValueError, match="already bound to another repository"):
        registry.bind_worktree(
            "worker-2", worker, common, "worker", None, None, False,
            observed_utc=OBSERVED_UTC_LATER, repo_id="repo-1",
        )


def test_bind_worktree_protects_main_checkout_but_registers_linked_worktree(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    worker = tmp_path / "linked-worker"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-qb", "worker", str(worker)], check=True)
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    registry.bind_worktree("thread-main", repo, common, "main", head, head, True, observed_utc=OBSERVED_UTC)
    registry.bind_worktree("thread-worker", worker, common, "worker", head, head, True, observed_utc=OBSERVED_UTC)

    rows = {row["absolute_canonical_path"]: row for row in registry.inventory()}
    assert rows[str(repo.resolve())]["kind"] == "DISCOVERED_UNMANAGED"
    assert rows[str(repo.resolve())]["disposable_registered"] == 0
    assert rows[str(worker.resolve())]["kind"] == "REGISTERED_DISPOSABLE"
    assert rows[str(worker.resolve())]["disposable_registered"] == 1


def test_bind_worktree_classification_conflict_rolls_back_atomically(tmp_path: Path) -> None:
    registry, common = _open_bound_registry(tmp_path)
    worker = tmp_path / "worker"
    worker.mkdir()
    registry.bind_worktree("worker-1", worker, common, "worker", None, None, False, observed_utc=OBSERVED_UTC)
    before_events = _count_rows(registry, "events")

    with pytest.raises(ValueError, match="classification cannot be changed"):
        registry.bind_worktree("worker-1", worker, common, "worker", None, None, True, observed_utc=OBSERVED_UTC_LATER)

    assert _count_rows(registry, "events") == before_events


def test_observe_git_worktree_rejects_relative_and_symlink_before_git_or_repo(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    target = tmp_path / "not-a-repo"
    target.mkdir()
    link = tmp_path / "link-to-not-a-repo"
    link.symlink_to(target)

    with pytest.raises(ValueError, match="must be absolute and may not be a symlink"):
        registry.observe_git_worktree(Path("relative/path"), tmp_path, None, "a" * 40, "git", OBSERVED_UTC)
    with pytest.raises(ValueError, match="must be absolute and may not be a symlink"):
        registry.observe_git_worktree(link, tmp_path, None, "a" * 40, "git", OBSERVED_UTC)


def test_observe_git_worktree_rejects_non_git_directory(tmp_path: Path) -> None:
    registry, common = _open_bound_registry(tmp_path)
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(ValueError, match="not a verified Git worktree"):
        registry.observe_git_worktree(plain, common, None, "a" * 40, "git", OBSERVED_UTC)


def test_observe_git_worktree_supports_detached_head_and_promotes_unknown(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    worker = tmp_path / "detached-worker"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", "-q", str(worker), head], check=True)
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    worktree_id = registry.observe_git_worktree(worker, common, None, head, "git", OBSERVED_UTC)
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET status='UNKNOWN' WHERE worktree_id=?", (worktree_id,))
    registry.observe_git_worktree(worker, common, None, head, "git", OBSERVED_UTC_LATER)

    row = registry.inventory()[0]
    assert row["worktree_id"] == worktree_id
    assert row["branch_ref"] is None
    assert row["status"] == "PRESENT"


def test_observe_git_worktree_rejects_missing_binding_and_mismatched_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    branch = "refs/heads/" + subprocess.check_output(
        ["git", "-C", str(repo), "branch", "--show-current"], text=True,
    ).strip()
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(ValueError, match="repository source binding is required"):
        registry.observe_git_worktree(repo, common, branch, head, "git", OBSERVED_UTC)

    other_common = _bind_second_repo(registry, tmp_path)
    assert other_common != common
    with pytest.raises(ValueError, match="does not match repository binding"):
        registry.observe_git_worktree(repo, common, branch, head, "git", OBSERVED_UTC)


def test_observe_git_worktree_rejects_path_bound_to_another_repository(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    branch = "refs/heads/" + subprocess.check_output(
        ["git", "-C", str(repo), "branch", "--show-current"], text=True,
    ).strip()
    registry = open_registry(tmp_path / "registry.sqlite3")
    other_common = _bind_second_repo(registry, tmp_path)
    registry.bind_worktree("thread-other", repo, other_common, None, None, None, False, observed_utc=OBSERVED_UTC)
    registry.bind_repository("repo-1", common, "origin", repo)

    with pytest.raises(ValueError, match="already bound to another repository"):
        registry.observe_git_worktree(repo, common, branch, head, "git", OBSERVED_UTC_LATER)


def test_observe_git_worktree_batch_rejects_missing_or_mismatched_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(ValueError, match="repository source binding is required"):
        registry.observe_git_worktree_batch([(repo, None, head, False)], common, "git", OBSERVED_UTC)

    _bind_second_repo(registry, tmp_path)
    with pytest.raises(ValueError, match="does not match repository binding"):
        registry.observe_git_worktree_batch([(repo, None, head, False)], common, "git", OBSERVED_UTC)


def test_observe_git_worktree_batch_rolls_back_mid_batch_availability_failure(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    worker = tmp_path / "worker"
    worker.mkdir()
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    with pytest.raises(ValueError, match="availability changed after Git preflight"):
        registry.observe_git_worktree_batch(
            [(repo, "refs/heads/main", head, False), (worker, "refs/heads/worker", head, True)],
            common, "git.worktree.list", OBSERVED_UTC,
        )

    assert registry.inventory() == ()
    assert _count_rows(registry, "events") == 0


def test_observe_git_worktree_batch_rolls_back_mid_batch_cross_repo_conflict(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    conflict = tmp_path / "conflict-worker"
    conflict.mkdir()
    registry = open_registry(tmp_path / "registry.sqlite3")
    other_common = _bind_second_repo(registry, tmp_path)
    registry.bind_worktree("thread-other", conflict, other_common, None, None, None, False, observed_utc=OBSERVED_UTC)
    registry.bind_repository("repo-1", common, "origin", repo)
    before_events = _count_rows(registry, "events")

    with pytest.raises(ValueError, match="already bound to another repository"):
        registry.observe_git_worktree_batch(
            [(repo, "refs/heads/main", head, False), (conflict, "refs/heads/c", head, False)],
            common, "git.worktree.list", OBSERVED_UTC_LATER,
        )

    assert len(registry.inventory()) == 1
    assert _count_rows(registry, "events") == before_events


def test_observe_git_worktree_batch_transitions_present_to_unknown_when_prunable(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    common, head = _init_git_repo(repo)
    worker = tmp_path / "ephemeral"
    worker.mkdir()
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    worktree_id = registry.observe_git_worktree_batch(
        [(worker, "refs/heads/w", head, False)], common, "git.worktree.list", OBSERVED_UTC,
    )[0]
    assert registry.inventory()[0]["status"] == "PRESENT"

    worker.rmdir()
    registry.observe_git_worktree_batch(
        [(worker, "refs/heads/w", head, True)], common, "git.worktree.list", OBSERVED_UTC_LATER,
    )
    row = registry.inventory()[0]
    assert row["worktree_id"] == worktree_id
    assert row["status"] == "UNKNOWN"


@pytest.mark.parametrize(("payload", "match"), [
    ({"unexpected": []}, "invalid observation envelope"),
    ({"threads": "not-a-list"}, "observation rows must be lists"),
    ({"threads": [{"id": "  "}]}, "native thread id is required"),
    ({"threads": [{"id": "n-1", "kind": "other", "projectId": "repo-1", "status": "idle"}]}, "outside the bound repository"),
    ({"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "idle", "title": 123}]}, "invalid optional observation field"),
    ({"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "idle", "cwd": "relative/dir"}]}, "must be absolute"),
])
def test_reconcile_observations_rejects_invalid_inputs(tmp_path: Path, payload: dict, match: str) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    with pytest.raises(ValueError, match=match):
        registry.reconcile_observations(payload, observed_source="codex_app.list_threads", observed_utc=OBSERVED_UTC)
    assert _count_rows(registry, "events") == 0


def test_reconcile_observations_rejects_missing_or_unknown_source_binding(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    with pytest.raises(ValueError, match="repository source binding is required"):
        registry.reconcile_observations({"threads": []}, observed_source="codex", observed_utc=OBSERVED_UTC)

    registry.source_binding = "ghost-repo"
    with pytest.raises(ValueError, match="repository source binding is unknown"):
        registry.reconcile_observations({"threads": []}, observed_source="codex", observed_utc=OBSERVED_UTC)


def test_reconcile_observations_preserves_exact_rejection_order(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    other_common = _bind_second_repo(registry, tmp_path)
    registry.source_binding = "repo-1"
    other_dir = tmp_path / "other-worktree"
    other_dir.mkdir()
    registry.bind_worktree("t-other", other_dir, other_common, None, None, None, False,
                           observed_utc=OBSERVED_UTC, repo_id="repo-2")
    symlink_cwd = tmp_path / "symlink-cwd"
    symlink_cwd.symlink_to(other_dir)

    # Repo/kind check fires before status and cwd checks.
    with pytest.raises(ValueError, match="outside the bound repository"):
        registry.reconcile_observations(
            {"threads": [{"id": "n-1", "kind": "bad", "projectId": "repo-1", "status": "bad", "cwd": str(symlink_cwd)}]},
            observed_source="codex", observed_utc=OBSERVED_UTC_LATER,
        )

    # Status check fires before optional field type check.
    with pytest.raises(ValueError, match="invalid observed thread status"):
        registry.reconcile_observations(
            {"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "bad", "title": 99}]},
            observed_source="codex", observed_utc=OBSERVED_UTC_LATER,
        )

    # Symlink cwd check fires before cross-repo worktree check.
    with pytest.raises(ValueError, match="worktree path may not be a symlink"):
        registry.reconcile_observations(
            {"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "idle", "cwd": str(symlink_cwd)}]},
            observed_source="codex", observed_utc=OBSERVED_UTC_LATER,
        )

    # Cross-repo worktree check fires on canonical path bound to repo-2.
    with pytest.raises(ValueError, match="bound to another repository"):
        registry.reconcile_observations(
            {"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "idle", "cwd": str(other_dir)}]},
            observed_source="codex", observed_utc=OBSERVED_UTC_LATER,
        )


def test_reconcile_observations_rolls_back_mid_batch_cwd_failure(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    good_dir = tmp_path / "good"
    good_dir.mkdir()
    link_dir = tmp_path / "bad-link"
    link_dir.symlink_to(good_dir)

    rows = {
        "threads": [{"id": "n-good", "kind": "codex", "projectId": "repo-1", "status": "active", "cwd": str(good_dir)}],
        "archived_threads": [{"id": "n-bad", "kind": "codex", "projectId": "repo-1", "status": "idle", "cwd": str(link_dir)}],
    }
    with pytest.raises(ValueError, match="worktree path may not be a symlink"):
        registry.reconcile_observations(rows, observed_source="codex", observed_utc=OBSERVED_UTC)

    assert _count_rows(registry, "threads") == 0
    assert _count_rows(registry, "worktrees") == 0
    assert _count_rows(registry, "events") == 0


def test_reconcile_observations_rolls_back_on_base_exception(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    original_record = registry._record_in_transaction
    calls = 0

    def _interrupt_second_record(db, event):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise KeyboardInterrupt("simulated interrupt")
        return original_record(db, event)

    monkeypatch.setattr(registry, "_record_in_transaction", _interrupt_second_record)
    rows = {"threads": [{"id": "n-1", "kind": "codex", "projectId": "repo-1", "status": "active"}]}

    with pytest.raises(KeyboardInterrupt, match="simulated interrupt"):
        registry.reconcile_observations(rows, observed_source="codex", observed_utc=OBSERVED_UTC)

    assert _count_rows(registry, "threads") == 0
    assert _count_rows(registry, "events") == 0


def _create_legacy_controller_registry(tmp_path: Path) -> Registry:
    path = tmp_path / "legacy-registry.sqlite3"
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE repositories(repo_id TEXT PRIMARY KEY, git_common_dir TEXT NOT NULL,
                origin_url TEXT NOT NULL, canonical_admin_checkout TEXT NOT NULL, observed_at TEXT NOT NULL);
            CREATE TABLE events(event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, object_type TEXT NOT NULL,
                object_key TEXT NOT NULL, observed_utc TEXT NOT NULL, recorder TEXT NOT NULL,
                evidence_kind TEXT NOT NULL, details_json TEXT NOT NULL);
            CREATE TABLE controllers(controller_id TEXT PRIMARY KEY, role TEXT NOT NULL, status TEXT NOT NULL,
                started_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_id TEXT NOT NULL);
            CREATE TABLE tasks(task_id TEXT PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT,
                worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL,
                candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL);
            CREATE TABLE admin_leases(lease_id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner_id TEXT NOT NULL,
                acquired_utc TEXT NOT NULL, expires_utc TEXT NOT NULL, fencing_token INTEGER NOT NULL);
            CREATE TABLE threads(thread_key TEXT PRIMARY KEY, native_thread_id TEXT UNIQUE,
                provisional_client_key TEXT, parent_thread_key TEXT, controller_id TEXT NOT NULL,
                actual_title TEXT, project_id TEXT, host_kind TEXT, worktree_id TEXT,
                activity_state TEXT NOT NULL, archive_state TEXT NOT NULL, archive_evidence TEXT,
                last_observed_at TEXT NOT NULL);
            CREATE TABLE worktrees(worktree_id TEXT PRIMARY KEY, repo_id TEXT NOT NULL,
                absolute_canonical_path TEXT NOT NULL UNIQUE, git_common_dir TEXT NOT NULL,
                branch_ref TEXT, base_sha TEXT, head_sha TEXT NOT NULL, kind TEXT NOT NULL,
                status TEXT NOT NULL, creation_run_id TEXT NOT NULL, disposable_registered INTEGER NOT NULL DEFAULT 0,
                retention_reason TEXT, bytes_allocated INTEGER, last_observed_at TEXT NOT NULL);
            PRAGMA user_version=1;
        """)
    registry = open_registry(path)
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True, exist_ok=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    return registry


def test_bind_native_thread_duplicate_native_id_rolls_back_atomically(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    registry.bind_native_thread("thread-1", "native-1", "First", "codex", "inventory", observed_utc=OBSERVED_UTC)
    before_events = _count_rows(registry, "events")

    with pytest.raises(ValueError, match="native thread id already bound"):
        registry.bind_native_thread("thread-2", "native-1", "Second", "codex", "inventory", observed_utc=OBSERVED_UTC_LATER)

    assert _count_rows(registry, "events") == before_events
    assert _count_rows(registry, "threads") == 1


def test_bind_native_thread_replacement_rejection_rolls_back_atomically(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    registry.bind_native_thread("thread-1", "native-1", "First", "codex", "inventory", observed_utc=OBSERVED_UTC)
    before_events = _count_rows(registry, "events")

    with pytest.raises(ValueError, match="native thread id cannot be replaced"):
        registry.bind_native_thread("thread-1", "native-2", "Updated", "codex", "inventory", observed_utc=OBSERVED_UTC_LATER)

    assert _count_rows(registry, "events") == before_events
    with registry._connect() as db:
        row = db.execute("SELECT native_thread_id, actual_title FROM threads WHERE thread_key='thread-1'").fetchone()
    assert tuple(row) == ("native-1", "First")


def test_bind_native_thread_rolls_back_on_base_exception(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    registry, _ = _open_bound_registry(tmp_path)

    def _interrupt_upsert(db, values):
        raise KeyboardInterrupt("simulated interrupt during upsert")

    monkeypatch.setattr(registry, "_upsert_thread", _interrupt_upsert)

    with pytest.raises(KeyboardInterrupt, match="simulated interrupt during upsert"):
        registry.bind_native_thread("thread-1", "native-1", "Title", "codex", "inventory", observed_utc=OBSERVED_UTC)

    assert _count_rows(registry, "events") == 0
    assert _count_rows(registry, "threads") == 0


def test_bind_native_thread_rebind_preserves_activity_and_archive_states(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    registry.bind_native_thread("thread-1", "native-1", "Before", "codex", "inventory", observed_utc=OBSERVED_UTC)
    registry.observe_thread_activity("thread-1", "active", "inventory", observed_utc=OBSERVED_UTC)
    registry.observe_archive("thread-1", "inventory", "ARCHIVED", observed_utc=OBSERVED_UTC)

    registry.bind_native_thread("thread-1", "native-1", "After", "codex", "inventory", observed_utc=OBSERVED_UTC_LATER)

    with registry._connect() as db:
        row = db.execute(
            "SELECT actual_title, activity_state, archive_state FROM threads WHERE thread_key='thread-1'"
        ).fetchone()
    assert tuple(row) == ("After", "active", "ARCHIVED")


def test_upsert_thread_requires_exactly_one_active_controller_and_rolls_back(tmp_path: Path) -> None:
    registry = _create_legacy_controller_registry(tmp_path)

    with pytest.raises(ValueError, match="exactly one active H0 controller"):
        registry.bind_native_thread("thread-1", "native-1", "Title", "codex", "inventory", observed_utc=OBSERVED_UTC)
    assert _count_rows(registry, "events") == 0
    assert _count_rows(registry, "threads") == 0

    with registry._connect() as db:
        db.execute("INSERT INTO controllers VALUES('h0-1','H0','ACTIVE','t1','t1','run-1')")
        db.execute("INSERT INTO controllers VALUES('h0-2','H0','ACTIVE','t2','t2','run-2')")
    with pytest.raises(ValueError, match="exactly one active H0 controller"):
        registry.bind_native_thread("thread-1", "native-1", "Title", "codex", "inventory", observed_utc=OBSERVED_UTC)
    assert _count_rows(registry, "events") == 0
    assert _count_rows(registry, "threads") == 0

    with registry._connect() as db:
        db.execute("UPDATE controllers SET status='STOPPED' WHERE controller_id='h0-2'")
    registry.bind_native_thread("thread-1", "native-1", "Title", "codex", "inventory", observed_utc=OBSERVED_UTC)
    with registry._connect() as db:
        row = db.execute("SELECT controller_id FROM threads WHERE thread_key='thread-1'").fetchone()
    assert tuple(row) == ("h0-1",)


def test_record_thread_create_response_duplicate_provisional_key_rolls_back(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    registry.record_thread_create_response("task-1", "client-1", "codex", observed_utc=OBSERVED_UTC)
    before_events = _count_rows(registry, "events")

    with pytest.raises(ValueError, match="provisional client id already bound"):
        registry.record_thread_create_response("task-2", "client-1", "codex", observed_utc=OBSERVED_UTC_LATER)

    assert _count_rows(registry, "events") == before_events
    assert _count_rows(registry, "threads") == 1


def test_admin_lease_rejects_stale_owner_and_advances_fencing_token(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    token1 = registry.acquire_admin_lease(
        "worktree-cleanup", "owner-1", "2026-11-17T10:00:00Z", "2026-11-17T10:05:00Z",
    )
    assert token1 == 1

    with pytest.raises(RuntimeError, match="leased by another owner"):
        registry.acquire_admin_lease(
            "worktree-cleanup", "owner-2", "2026-11-17T10:04:59Z", "2026-11-17T10:10:00Z",
        )

    token2 = registry.acquire_admin_lease(
        "worktree-cleanup", "owner-2", "2026-11-17T10:05:00Z", "2026-11-17T10:10:00Z",
    )
    assert token2 == 2
    assert registry.release_admin_lease("worktree-cleanup", "owner-1", token1) is False
    assert registry.release_admin_lease("worktree-cleanup", "owner-2", token1) is False
    assert registry.release_admin_lease("worktree-cleanup", "owner-2", token2) is True


def test_bind_native_thread_respects_begin_immediate_lock_serialization(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    contended = open_registry(registry.path, timeout_seconds=0.05)
    contended.source_binding = "repo-1"

    locker = sqlite3.connect(registry.path, isolation_level=None)
    try:
        locker.execute("BEGIN IMMEDIATE")
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            contended.bind_native_thread("thread-locked", "native-locked", "Locked", "codex", "inventory", observed_utc=OBSERVED_UTC)
    finally:
        locker.execute("ROLLBACK")
        locker.close()

    assert _count_rows(registry, "events") == 0
    assert _count_rows(registry, "threads") == 0

    contended.bind_native_thread("thread-locked", "native-locked", "Locked", "codex", "inventory", observed_utc=OBSERVED_UTC)
    assert _count_rows(registry, "events") == 1
    assert _count_rows(registry, "threads") == 1


def _concurrent_bind_worker(path: Path, index: int, barrier: threading.Barrier, errors: list[Exception]) -> None:
    writer = open_registry(path, timeout_seconds=5.0)
    writer.source_binding = "repo-1"
    try:
        barrier.wait(timeout=5.0)
        writer.bind_native_thread(
            f"thread-{index}", f"native-{index}", f"Title {index}", "codex", "inventory",
            observed_utc=OBSERVED_UTC,
        )
    except (sqlite3.Error, ValueError, RuntimeError, threading.BrokenBarrierError) as exc:
        errors.append(exc)


def test_concurrent_bind_native_thread_writers_serialize_cleanly(tmp_path: Path) -> None:
    registry, _ = _open_bound_registry(tmp_path)
    barrier = threading.Barrier(2)
    errors: list[Exception] = []
    first = threading.Thread(target=_concurrent_bind_worker, args=(registry.path, 0, barrier, errors))
    second = threading.Thread(target=_concurrent_bind_worker, args=(registry.path, 1, barrier, errors))
    first.start()
    second.start()
    first.join(timeout=10.0)
    second.join(timeout=10.0)

    assert errors == []
    assert _count_rows(registry, "threads") == 2
    assert _count_rows(registry, "events") == 2

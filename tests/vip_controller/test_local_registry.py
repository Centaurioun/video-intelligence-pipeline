import sqlite3
import subprocess
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import (
    RegistryEvent,
    open_registry,
    resolve_registry_path,
)


def test_registry_path_is_pinned_under_git_metadata(tmp_path: Path) -> None:
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)

    assert resolve_registry_path(common) == common / "vip-local" / "registry.sqlite3"
    with pytest.raises(ValueError, match="does not match"):
        resolve_registry_path(common, configured_path=tmp_path / "elsewhere.sqlite3")


def test_event_record_is_idempotent_but_rejects_payload_changes(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    event = RegistryEvent("event-1", "TASK_OBSERVED", "task", "task-1", "2026-11-17T00:00:00Z",
                          "controller-1", "LOCAL_OBSERVATION", {"status": "completed"}, "repo-1")

    assert registry.record(event) is True
    assert registry.record(event) is False
    with pytest.raises(ValueError, match="event id reused"):
        registry.record(RegistryEvent(**{**event.__dict__, "details": {"status": "failed"}}))
    with sqlite3.connect(registry.path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)


def test_unknown_schema_version_preserves_database_bytes(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA user_version=999")
    before = path.read_bytes()

    with pytest.raises(RuntimeError, match="unsupported registry schema"):
        open_registry(path)

    assert path.read_bytes() == before


def test_missing_source_binding_is_rejected(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    event = RegistryEvent("event-2", "TASK_OBSERVED", "task", "task-1", "now",
                          "controller-1", "LOCAL_OBSERVATION", {}, "missing")
    with pytest.raises(ValueError, match="source binding"):
        registry.record(event)


def test_archiving_thread_does_not_remove_or_dispose_its_worktree(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    registry.bind_native_thread("worker-1", "native-1", "shared title", "codex", "native inventory")
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")

    registry.observe_archive("worker-1", "native inventory", "ARCHIVED")

    row = registry.inventory()[0]
    assert row["status"] == "PRESENT"
    assert row["kind"] == "DISCOVERED_UNMANAGED"
    assert candidate.exists()


def test_native_thread_id_is_unique_but_title_is_not(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.bind_native_thread("first", "native-1", "same title", "codex", "inventory")
    registry.bind_native_thread("second", None, "same title", "codex", "pending response")
    with pytest.raises(ValueError, match="already bound"):
        registry.bind_native_thread("third", "native-1", "other title", "codex", "inventory")


def test_observations_append_events_atomically_and_repeat_idempotently(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()

    registry.bind_native_thread("worker-1", "native-1", "title", "codex", "inventory")
    registry.bind_native_thread("worker-1", "native-1", "title", "codex", "inventory")
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")
    registry.observe_archive("worker-1", "inventory", "ARCHIVED")
    registry.observe_archive("worker-1", "inventory", "ARCHIVED")

    with sqlite3.connect(registry.path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 3
        assert db.execute("SELECT archive_state FROM threads WHERE thread_key='worker-1'").fetchone()[0] == "ARCHIVED"


def test_worktree_rebinding_cannot_change_registered_disposable_class(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")

    with pytest.raises(ValueError, match="classification"):
        registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                               "b" * 40, True, observed_utc="2026-11-17T00:00:00Z")


def test_reopened_registry_can_bind_worktree_with_explicit_repository(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    reopened = open_registry(path)
    candidate = tmp_path / "worker"
    candidate.mkdir()

    reopened.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, repo_id="repo-1", observed_utc="2026-11-17T00:00:00Z")

    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1


def test_provisional_thread_id_can_be_reconciled_without_relaunch(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    with registry._connect() as db:
        db.execute("INSERT INTO controllers VALUES('controller-1','H0','ACTIVE','now','now','run-1')")

    registry.record_thread_create_intent("run-1", "task-1", "intent-1")
    registry.record_thread_create_response("task-1", "client-1", "Codex response")
    report = registry.reconcile_native_thread("client-1", "native-1", "title", "codex", "native inventory")

    assert report == "BOUND"
    with sqlite3.connect(registry.path) as db:
        assert db.execute("SELECT native_thread_id, provisional_client_key FROM threads").fetchone() == ("native-1", "client-1")
        assert db.execute("SELECT status FROM tasks WHERE task_id='task-1'").fetchone() == ("DISPATCH_PENDING",)


def test_unknown_provisional_thread_remains_pending(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.record_thread_create_response("task-1", "client-unknown", "Codex response")

    assert registry.reconcile_native_thread("client-unknown", None, None, None, "inventory") == "PENDING"


def test_completed_worktree_plan_is_audited_without_removal(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, True, observed_utc="2026-11-17T00:00:00Z")
    with sqlite3.connect(registry.path) as db:
        worktree_id = db.execute("SELECT worktree_id FROM worktrees").fetchone()[0]
        db.execute("UPDATE worktrees SET status='COMPLETED' WHERE worktree_id=?", (worktree_id,))

    plan = registry.plan_remove_completed("plan-1", "2026-11-17T00:00:00Z")

    assert plan[0]["worktree_id"] == worktree_id
    assert plan[0]["disposition"] == "PRESERVED_PENDING_EXPLICIT_APPROVAL"
    assert candidate.exists()
    assert registry.plan_remove_completed("plan-1", "2026-11-17T00:00:00Z") == plan
    second = tmp_path / "worker-2"
    second.mkdir()
    registry.bind_worktree("thread-2", second, tmp_path / "repo/.git", "worker-2", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")
    with sqlite3.connect(registry.path) as db:
        db.execute("UPDATE worktrees SET status='COMPLETED' WHERE absolute_canonical_path=?", (str(second),))
    with pytest.raises(ValueError, match="different candidate set"):
        registry.plan_remove_completed("plan-1", "2026-11-17T00:01:00Z")


def test_registry_preserves_and_appends_to_existing_eight_column_events_schema(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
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
            INSERT INTO events VALUES('prior','TASK_OBSERVED','task','t1','now','h0','LOCAL','{}');
            INSERT INTO controllers VALUES('h0','H0','ACTIVE','now','now','run-1');
            PRAGMA user_version=1;
        """)

    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    worker = tmp_path / "worker"
    worker.mkdir()
    registry.record_thread_create_intent("run-1", "task-2", "intent-2")
    registry.record_thread_create_response("task-2", "client-2", "Codex client response")
    assert registry.reconcile_native_thread("client-2", "native-2", "title", "codex", "Codex inventory") == "BOUND"
    registry.bind_worktree("pending:task-2", worker, tmp_path / "repo/.git", "branch", "base", "head", False,
                           observed_utc="2026-11-17T00:00:00Z", creation_run_id="run-1")
    event = RegistryEvent("event-1", "TASK_OBSERVED", "task", "t2", "now",
                          "h0", "LOCAL", {"status": "done"}, "repo-1")
    assert registry.record(event)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone() == (6,)
        assert db.execute("SELECT COUNT(*) FROM controllers").fetchone() == (1,)
        assert db.execute("SELECT native_thread_id FROM threads WHERE thread_key='pending:task-2'").fetchone() == ("native-2",)
        assert db.execute("SELECT creation_run_id,head_sha FROM worktrees").fetchone() == ("run-1", "head")
        assert db.execute("PRAGMA user_version").fetchone() == (3,)
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)


def test_native_thread_identity_cannot_be_replaced(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.bind_native_thread("thread-1", "native-1", "title", "codex", "inventory")

    with pytest.raises(ValueError, match="cannot be replaced"):
        registry.bind_native_thread("thread-1", "native-2", "title", "codex", "inventory")


def test_threads_sharing_a_checkout_share_one_worktree_record(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    with registry._connect() as db:
        db.execute("INSERT INTO controllers VALUES('controller-1','H0','ACTIVE','now','now','run-1')")
    checkout = tmp_path / "shared"
    checkout.mkdir()
    registry.bind_native_thread("thread-1", "native-1", "one", "codex", "inventory")
    registry.bind_native_thread("thread-2", "native-2", "two", "codex", "inventory")

    for thread in ("thread-1", "thread-2"):
        registry.bind_worktree(thread, checkout, common, "branch", "base", "head", False,
                               observed_utc="2026-11-17T00:00:00Z")

    assert len(registry.inventory()) == 1
    with registry._connect() as db:
        ids = db.execute("SELECT worktree_id FROM threads ORDER BY thread_key").fetchall()
    assert ids[0][0] == ids[1][0]


def test_main_checkout_is_never_registered_disposable(tmp_path: Path) -> None:
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    common = repo / ".git"
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)
    registry.bind_worktree("thread-1", repo, common, "main", None, None, True,
                           observed_utc="2026-11-17T00:00:00Z")

    assert registry.inventory()[0]["disposable_registered"] == 0


def test_missing_worktree_path_is_preserved_as_unknown(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    missing = tmp_path / "gone"
    registry.bind_worktree("thread-1", missing, common, None, None, "head", True,
                           observed_utc="2026-11-17T00:00:00Z")

    row = registry.inventory()[0]
    assert row["absolute_canonical_path"] == str(missing)
    assert row["status"] == "UNKNOWN"
    assert row["disposable_registered"] == 0


def _git(path: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def _approved_synthetic_worktree(tmp_path: Path):
    from scripts.vip_controller.worktree_lifecycle import RemovalEvidence

    repo = tmp_path / "repo"
    remote = tmp_path / "remote.git"
    managed_root = tmp_path / "managed"
    candidate = managed_root / "worker"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.invalid")
    (repo / "README.md").write_text("fixture\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "fixture")
    _git(repo, "branch", "-M", "main")
    _git(repo, "remote", "add", "origin", str(remote))
    _git(repo, "push", "-u", "origin", "main")
    managed_root.mkdir()
    _git(repo, "worktree", "add", "-b", "worker", str(candidate), "main")
    _git(candidate, "push", "-u", "origin", "worker")
    head = _git(candidate, "rev-parse", "HEAD")

    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", repo / ".git", str(remote), repo)
    with registry._connect() as db:
        db.execute("INSERT INTO controllers VALUES('controller-1','H0','ACTIVE','now','now','run-1')")
    registry.record_thread_create_intent("run-1", "task-1", "intent-1")
    registry.record_thread_create_response("task-1", "client-1", "Codex response")
    registry.reconcile_native_thread("client-1", "native-1", "synthetic", "codex", "thread inventory")
    thread_key = "pending:task-1"
    registry.bind_worktree(thread_key, candidate, repo / ".git", "worker", head, head, True,
                           observed_utc="2026-11-17T00:00:00Z", creation_run_id="run-1")
    registry.observe_thread_activity(thread_key, "idle", "fresh thread inventory")
    with registry._connect() as db:
        db.execute("UPDATE tasks SET status='COMPLETED' WHERE task_id='task-1'")
        db.execute("UPDATE worktrees SET status='COMPLETED'")
    registry.plan_remove_completed("plan-1", "2026-11-17T00:00:00Z")
    registry.approve_removal("plan-1", registry.inventory()[0]["worktree_id"],
                             "synthetic-owner-instruction", "2026-11-17T00:00:01Z")
    evidence = RemovalEvidence(
        disposable_registered=True, registration_run_id="run-1", registered_path=candidate,
        registered_head=head, authorization_run_id="run-1", expected_run_id="run-1",
        authorized_path=candidate, authorized_head=head, exact_authorization=True,
        inactive_thread=True, inactive_process=True, no_active_lease=True,
        commits_remotely_reachable=True, evidence_remotely_reachable=True,
        recovery_proof_passed=True,
    )
    return registry, candidate, managed_root, head, evidence


def test_removal_requires_exact_owner_approval(tmp_path: Path) -> None:
    registry, candidate, managed_root, head, evidence = _approved_synthetic_worktree(tmp_path)
    with registry._connect() as db:
        db.execute("DELETE FROM events WHERE event_type='WORKTREE_REMOVAL_APPROVAL'")
    now = datetime.now(timezone.utc).isoformat()

    with pytest.raises(PermissionError, match="approval"):
        registry.remove_approved_worktree("plan-1", registry.inventory()[0]["worktree_id"],
                                          "synthetic-owner-instruction", managed_root, evidence,
                                          now, now_utc=now)
    assert candidate.exists()


def test_removal_rejects_mismatched_fresh_evidence(tmp_path: Path) -> None:
    registry, candidate, managed_root, head, evidence = _approved_synthetic_worktree(tmp_path)
    now = datetime.now(timezone.utc).isoformat()
    stale_target = replace(evidence, authorized_head="0" * 40)

    with pytest.raises(PermissionError, match="incomplete or does not match"):
        registry.remove_approved_worktree("plan-1", registry.inventory()[0]["worktree_id"],
                                          "synthetic-owner-instruction", managed_root, stale_target,
                                          now, now_utc=now)
    assert candidate.exists()


def test_approved_removal_uses_non_force_lifecycle_in_temp_repo(tmp_path: Path) -> None:
    registry, candidate, managed_root, head, evidence = _approved_synthetic_worktree(tmp_path)
    now = datetime.now(timezone.utc).isoformat()

    receipt = registry.remove_approved_worktree("plan-1", registry.inventory()[0]["worktree_id"],
                                               "synthetic-owner-instruction", managed_root, evidence,
                                               now, now_utc=now)

    assert receipt["removed"] is True
    assert receipt["head"] == head
    assert not candidate.exists()
    assert registry.inventory()[0]["status"] == "REMOVED"


def test_admin_lease_uses_fencing_token_and_refuses_another_live_owner(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    token = registry.acquire_admin_lease("worktree-removal", "h0", "2026-11-17T00:00:00Z",
                                         "2026-11-17T00:10:00Z")
    with pytest.raises(RuntimeError, match="leased by another owner"):
        registry.acquire_admin_lease("worktree-removal", "worker", "2026-11-17T00:01:00Z",
                                     "2026-11-17T00:11:00Z")
    assert registry.release_admin_lease("worktree-removal", "h0", token + 1) is False
    assert registry.release_admin_lease("worktree-removal", "h0", token) is True

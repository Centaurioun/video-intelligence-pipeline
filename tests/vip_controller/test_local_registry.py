import json
import multiprocessing
import os
import sqlite3
import subprocess
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import (
    RegistryEvent,
    open_registry,
    resolve_registry_path,
)

OBSERVED_UTC = "2026-11-17T10:11:12Z"


def _record_concurrent_event(path: str, event_id: str, start: object) -> None:
    registry = open_registry(Path(path))
    parent = Path(path).parent
    registry.bind_repository("repo-1", parent / "repo/.git", "origin", parent / "repo")
    start.wait(timeout=10)
    event = RegistryEvent(event_id, "TASK_OBSERVED", "task", event_id, OBSERVED_UTC,
                          "controller-1", "LOCAL_OBSERVATION", {}, "repo-1")
    registry.record(event)


def _persist_provisional_response_then_exit(path: str) -> None:
    registry = open_registry(Path(path))
    parent = Path(path).parent
    registry.bind_repository("repo-1", parent / "repo/.git", "origin", parent / "repo")
    registry.record_thread_create_response("task-1", "client-1", "Codex response",
                                           observed_utc=OBSERVED_UTC)
    os._exit(0)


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


def test_corrupt_database_bytes_are_preserved_on_open_failure(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    original = b"not a sqlite database; preserve these bytes"
    path.write_bytes(original)

    with pytest.raises(sqlite3.DatabaseError):
        open_registry(path)

    assert path.read_bytes() == original


def test_unversioned_database_with_existing_schema_is_preserved(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE events (unrecognized_column TEXT)")
    before = path.read_bytes()

    with pytest.raises(RuntimeError, match="unversioned registry contains schema objects"):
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
    registry.bind_native_thread("worker-1", "native-1", "shared title", "codex", "native inventory",
                                observed_utc=OBSERVED_UTC)
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")

    registry.observe_archive("worker-1", "native inventory", "ARCHIVED", observed_utc=OBSERVED_UTC)

    row = registry.inventory()[0]
    assert row["status"] == "PRESENT"
    assert row["kind"] == "DISCOVERED_UNMANAGED"
    assert candidate.exists()


def test_native_thread_id_is_unique_but_title_is_not(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.bind_native_thread("first", "native-1", "same title", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)
    registry.bind_native_thread("second", None, "same title", "codex", "pending response",
                                observed_utc=OBSERVED_UTC)
    with pytest.raises(ValueError, match="already bound"):
        registry.bind_native_thread("third", "native-1", "other title", "codex", "inventory",
                                    observed_utc=OBSERVED_UTC)


def test_observations_append_events_atomically_and_repeat_idempotently(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()

    registry.bind_native_thread("worker-1", "native-1", "title", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)
    registry.bind_native_thread("worker-1", "native-1", "title", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z")
    registry.observe_archive("worker-1", "inventory", "ARCHIVED", observed_utc=OBSERVED_UTC)
    registry.observe_archive("worker-1", "inventory", "ARCHIVED", observed_utc=OBSERVED_UTC)

    with sqlite3.connect(registry.path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 3
        assert db.execute("SELECT archive_state FROM threads WHERE thread_key='worker-1'").fetchone()[0] == "ARCHIVED"


def test_git_worktree_batch_records_unavailable_as_unknown_without_reclassification(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    registry.bind_repository("repo-1", common, "origin", repo)
    path = tmp_path / "known-protected-path"
    head = "a" * 40
    worktree_id = registry.observe_git_worktree_batch(
        [(path, "refs/heads/protected", head, True)], common, "git.worktree.list", OBSERVED_UTC
    )[0]

    with registry._connect() as db:
        db.execute("UPDATE worktrees SET kind='ADMIN',disposable_registered=0,creation_run_id='protected'")
        row = db.execute("SELECT status,kind,disposable_registered,creation_run_id,head_sha FROM worktrees").fetchone()
    assert tuple(row) == ("UNKNOWN", "ADMIN", 0, "protected", head)
    assert registry.inventory()[0]["worktree_id"] == worktree_id


@pytest.mark.parametrize("protected_status", [
    "PRESENT_DIRTY_PRESERVED", "PRESENT_BLOCKED_CLEAN", "PRESENT_CLEAN",
])
def test_prunable_worktree_observation_preserves_protected_status(tmp_path: Path,
                                                                  protected_status: str) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    registry.bind_repository("repo-1", common, "origin", repo)
    path = tmp_path / "known-protected-path"
    head = "a" * 40
    worktree_id = registry.observe_git_worktree_batch(
        [(path, "refs/heads/protected", head, True)], common, "git.worktree.list", OBSERVED_UTC
    )[0]
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET status=? WHERE worktree_id=?", (protected_status, worktree_id))

    registry.observe_git_worktree_batch(
        [(path, "refs/heads/protected", head, True)], common, "git.worktree.list", "2026-11-17T10:12:00Z"
    )

    with registry._connect() as db:
        row = db.execute("SELECT status,kind,disposable_registered FROM worktrees WHERE worktree_id=?",
                         (worktree_id,)).fetchone()
        details = json.loads(db.execute("SELECT details_json FROM events WHERE event_type=? "
                                        "ORDER BY observed_utc DESC LIMIT 1",
                                        ("GIT_WORKTREE_OBSERVED",)).fetchone()[0])
    assert tuple(row) == (protected_status, "DISCOVERED_UNMANAGED", 0)
    assert details["availability"] == "UNKNOWN"


def test_thread_observation_source_and_utc_are_stored_separately(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    observed_utc = "2026-11-17T10:11:12Z"
    source = "codex_app.list_threads"

    registry.bind_native_thread("thread-1", "native-1", "Worker", "local", source,
                                observed_utc=observed_utc)
    registry.observe_thread_activity("thread-1", "idle", source, observed_utc=observed_utc)
    registry.observe_archive("thread-1", source, "UNKNOWN", observed_utc=observed_utc)

    with registry._connect() as db:
        rows = db.execute("SELECT event_type,observed_utc,details_json FROM events ORDER BY event_type").fetchall()
        last_observed = db.execute("SELECT last_observed_at FROM threads WHERE thread_key='thread-1'").fetchone()[0]
    assert len(rows) == 3
    assert all(row[1] == observed_utc for row in rows)
    assert all(json.loads(row[2])["observed_source"] == source for row in rows)
    assert last_observed == observed_utc


@pytest.mark.parametrize("observed_utc", ["2026-11-17T10:11:12", "not-a-time"])
def test_thread_observations_reject_timestamps_without_timezone(tmp_path: Path, observed_utc: str) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")

    with pytest.raises(ValueError, match="UTC timestamp"):
        registry.bind_native_thread("thread-1", "native-1", "Worker", "local", "codex_app.list_threads",
                                    observed_utc=observed_utc)

    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0


def test_reconcile_observations_replay_is_idempotent_and_keeps_lifecycle_dimensions(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    rows = {"threads": [{"id": "native-1", "kind": "codex", "projectId": "repo-1",
                         "status": "notLoaded", "title": "Observed", "cwd": str(tmp_path / "gone")}],
            "archived_threads": [{"id": "native-2", "kind": "codex", "projectId": "repo-1",
                                  "status": "idle", "title": "Archived"}]}
    first = registry.reconcile_observations(rows, observed_source="codex_app.list_threads",
                                             observed_utc=OBSERVED_UTC)
    second = registry.reconcile_observations(rows, observed_source="codex_app.list_threads",
                                              observed_utc=OBSERVED_UTC)
    assert first == second
    assert first.threads_observed == 2
    assert first.worktrees_observed == 1
    with registry._connect() as db:
        states = db.execute("SELECT archive_state,activity_state FROM threads ORDER BY native_thread_id").fetchall()
        worktree = db.execute("SELECT status,kind FROM worktrees").fetchone()
    assert [tuple(row) for row in states] == [("UNKNOWN", "notLoaded"), ("ARCHIVED", "idle")]
    assert tuple(worktree) == ("UNKNOWN", "DISCOVERED_UNMANAGED")


@pytest.mark.parametrize("thread_key", ["native:native-1", "thread:native-1", "intent:native-1"])
def test_reconcile_updates_a_native_thread_under_its_existing_key(tmp_path: Path, thread_key: str) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    path = tmp_path / "worktree"
    path.mkdir()
    registry.bind_native_thread(thread_key, "native-1", "Before", "local", "seed",
                                observed_utc=OBSERVED_UTC)
    registry.bind_worktree(thread_key, path, common, "worker", "base", "head", False,
                           observed_utc=OBSERVED_UTC, repo_id="repo-1")

    registry.reconcile_observations({"threads": [{
        "id": "native-1", "kind": "codex", "projectId": "repo-1", "status": "active",
        "title": "After", "cwd": str(path),
    }]}, observed_source="codex_app.list_threads", observed_utc="2026-11-17T10:12:00Z")

    with registry._connect() as db:
        threads = db.execute("SELECT thread_key,native_thread_id,actual_title,activity_state,worktree_id "
                             "FROM threads").fetchall()
        worktree = db.execute("SELECT branch_ref,head_sha FROM worktrees").fetchone()
    assert len(threads) == 1
    assert tuple(threads[0][:4]) == (thread_key, "native-1", "After", "active")
    assert threads[0][4] is not None
    assert tuple(worktree) == ("worker", "head")


def test_reconcile_does_not_claim_an_unbound_canonical_thread_key(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.bind_native_thread("codex:native-1", None, "Provisional", "local", "seed",
                                observed_utc=OBSERVED_UTC)
    before = registry.path.read_bytes()

    with pytest.raises(ValueError, match="unbound"):
        registry.reconcile_observations({"threads": [{
            "id": "native-1", "kind": "codex", "projectId": "repo-1", "status": "active",
        }]}, observed_source="codex_app.list_threads", observed_utc="2026-11-17T10:12:00Z")

    assert registry.path.read_bytes() == before
    with registry._connect() as db:
        row = db.execute("SELECT native_thread_id,actual_title FROM threads "
                         "WHERE thread_key='codex:native-1'").fetchone()
    assert tuple(row) == (None, "Provisional")


@pytest.mark.parametrize("rows", [
    {"threads": [{"id": "same", "kind": "codex", "projectId": "repo-1", "status": "idle"},
                  {"id": "same", "kind": "codex", "projectId": "repo-1", "status": "active"}]},
    {"threads": [{"id": "native-1", "kind": "codex", "projectId": "repo-1", "status": "terminated"}]},
])
def test_reconcile_invalid_batch_writes_nothing(tmp_path: Path, rows: dict) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    with pytest.raises(ValueError):
        registry.reconcile_observations(rows, observed_source="codex_app.list_threads",
                                        observed_utc=OBSERVED_UTC)
    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0


def test_reconcile_conflicting_late_key_leaves_database_bytes_unchanged(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.bind_native_thread("codex:bad-id", "different-native-id", "Existing", None,
                                "seed", observed_utc=OBSERVED_UTC)
    before = registry.path.read_bytes()
    rows = {"threads": [
        {"id": "good-id", "kind": "codex", "projectId": "repo-1", "status": "idle"},
        {"id": "bad-id", "kind": "codex", "projectId": "repo-1", "status": "active"},
    ]}

    with pytest.raises(ValueError, match="another id"):
        registry.reconcile_observations(rows, observed_source="codex_app.list_threads",
                                        observed_utc=OBSERVED_UTC)

    assert registry.path.read_bytes() == before
    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM threads").fetchone()[0] == 1


def test_reconcile_preserves_existing_worktree_classification_and_status(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    path = tmp_path / "existing"
    path.mkdir()
    registry.bind_native_thread("codex:native-1", "native-1", "Before", None,
                                "seed", observed_utc=OBSERVED_UTC)
    registry.bind_worktree("codex:native-1", path, common, None, None, None, False,
                           observed_utc=OBSERVED_UTC, repo_id="repo-1")
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET kind='ADMIN',status='PRESENT_DIRTY_PRESERVED'")
    registry.reconcile_observations({"archived_threads": [{
        "id": "native-1", "kind": "codex", "projectId": "repo-1", "status": "notLoaded",
        "title": "After", "cwd": str(path),
    }]}, observed_source="codex_app.archived_threads", observed_utc="2026-11-17T10:12:00Z")
    registry.reconcile_observations({"archived_threads": [{
        "id": "native-1", "kind": "codex", "projectId": "repo-1", "status": "notLoaded",
        "cwd": str(path),
    }]}, observed_source="codex_app.archived_threads", observed_utc="2026-11-17T10:13:00Z")
    with registry._connect() as db:
        state = db.execute("SELECT kind,status FROM worktrees").fetchone()
        thread = db.execute("SELECT archive_state,activity_state,actual_title FROM threads").fetchone()
    assert tuple(state) == ("ADMIN", "PRESENT_DIRTY_PRESERVED")
    assert tuple(thread) == ("ARCHIVED", "notLoaded", "After")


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
    registry.record_thread_create_response("task-1", "client-1", "Codex response",
                                           observed_utc=OBSERVED_UTC)
    report = registry.reconcile_native_thread("client-1", "native-1", "title", "codex", "native inventory",
                                              observed_utc=OBSERVED_UTC)

    assert report == "BOUND"
    with sqlite3.connect(registry.path) as db:
        assert db.execute("SELECT native_thread_id, provisional_client_key FROM threads").fetchone() == ("native-1", "client-1")
        assert db.execute("SELECT status FROM tasks WHERE task_id='task-1'").fetchone() == ("DISPATCH_PENDING",)


def test_unknown_provisional_thread_remains_pending(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    registry.record_thread_create_response("task-1", "client-unknown", "Codex response",
                                           observed_utc=OBSERVED_UTC)

    assert registry.reconcile_native_thread("client-unknown", None, None, None, "inventory",
                                            observed_utc=OBSERVED_UTC) == "PENDING"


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
    registry.record_thread_create_response("task-2", "client-2", "Codex client response",
                                           observed_utc=OBSERVED_UTC)
    assert registry.reconcile_native_thread("client-2", "native-2", "title", "codex", "Codex inventory",
                                            observed_utc=OBSERVED_UTC) == "BOUND"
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
    registry.bind_native_thread("thread-1", "native-1", "title", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)

    with pytest.raises(ValueError, match="cannot be replaced"):
        registry.bind_native_thread("thread-1", "native-2", "title", "codex", "inventory",
                                    observed_utc=OBSERVED_UTC)


def test_v3_schema_with_unrelated_columns_is_rejected_without_mutation(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    with sqlite3.connect(path) as db:
        for table in ("repositories", "controllers", "threads", "worktrees", "tasks", "events", "admin_leases"):
            db.execute(f"CREATE TABLE {table}(unrelated TEXT)")
        db.execute("PRAGMA user_version=3")
    before = path.read_bytes()

    with pytest.raises(RuntimeError, match="missing required columns"):
        open_registry(path)

    assert path.read_bytes() == before


def test_v3_schema_requires_the_provisional_thread_uniqueness_constraint(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    open_registry(path)
    with sqlite3.connect(path) as db:
        db.execute("DROP INDEX idx_threads_provisional_client_key")

    with pytest.raises(RuntimeError, match="missing a unique constraint on threads.provisional_client_key"):
        open_registry(path)


def test_v3_schema_rejects_a_non_enforcing_partial_provisional_index(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    open_registry(path)
    with sqlite3.connect(path) as db:
        db.execute("DROP INDEX idx_threads_provisional_client_key")
        db.execute("CREATE UNIQUE INDEX idx_threads_provisional_client_key "
                   "ON threads(provisional_client_key) WHERE 1=0")

    with pytest.raises(RuntimeError, match="missing a unique constraint on threads.provisional_client_key"):
        open_registry(path)


def test_v3_schema_rejects_a_wrong_required_column_type(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    open_registry(path)
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE tasks RENAME TO prior_tasks")
        db.execute("""CREATE TABLE tasks(
            task_id INTEGER PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT,
            worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL,
            candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL)""")
    before = path.read_bytes()

    with pytest.raises(RuntimeError, match="invalid column types in tasks: task_id"):
        open_registry(path)

    assert path.read_bytes() == before


def test_failed_v1_migration_rolls_back_all_schema_changes(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE repositories(repo_id TEXT PRIMARY KEY, git_common_dir TEXT NOT NULL,
                origin_url TEXT NOT NULL, canonical_admin_checkout TEXT NOT NULL, observed_at TEXT NOT NULL);
            CREATE TABLE events(event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, object_type TEXT NOT NULL,
                object_key TEXT NOT NULL, observed_utc TEXT NOT NULL, recorder TEXT NOT NULL,
                evidence_kind TEXT NOT NULL, details_json TEXT NOT NULL);
            CREATE TABLE threads(thread_key TEXT PRIMARY KEY);
            CREATE TABLE worktrees(worktree_id TEXT PRIMARY KEY);
            PRAGMA user_version=1;
        """)

    with pytest.raises(sqlite3.OperationalError, match="no such column: provisional_client_key"):
        open_registry(path)

    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert "source_binding" not in {row[1] for row in db.execute("PRAGMA table_info(events)")}
        assert "worktree_id" not in {row[1] for row in db.execute("PRAGMA table_info(threads)")}


def test_threads_sharing_a_checkout_share_one_worktree_record(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    with registry._connect() as db:
        db.execute("INSERT INTO controllers VALUES('controller-1','H0','ACTIVE','now','now','run-1')")
    checkout = tmp_path / "shared"
    checkout.mkdir()
    registry.bind_native_thread("thread-1", "native-1", "one", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)
    registry.bind_native_thread("thread-2", "native-2", "two", "codex", "inventory",
                                observed_utc=OBSERVED_UTC)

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


def test_admin_lease_uses_fencing_token_and_refuses_another_live_owner(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    token = registry.acquire_admin_lease("worktree-removal", "h0", "2026-11-17T00:00:00Z",
                                         "2026-11-17T00:10:00Z")
    with pytest.raises(RuntimeError, match="leased by another owner"):
        registry.acquire_admin_lease("worktree-removal", "worker", "2026-11-17T00:01:00Z",
                                     "2026-11-17T00:11:00Z")
    assert registry.release_admin_lease("worktree-removal", "h0", token + 1) is False
    assert registry.release_admin_lease("worktree-removal", "h0", token) is True


def test_two_process_writers_preserve_both_events(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    ctx = multiprocessing.get_context("spawn")
    start = ctx.Event()
    writers = [ctx.Process(target=_record_concurrent_event, args=(str(path), f"event-{n}", start))
               for n in range(2)]
    for writer in writers:
        writer.start()
    start.set()
    for writer in writers:
        writer.join(timeout=15)
        if writer.is_alive():
            writer.terminate()
            writer.join(timeout=5)
        assert writer.exitcode == 0

    with sqlite3.connect(path) as db:
        assert db.execute("SELECT event_id FROM events ORDER BY event_id").fetchall() == [
            ("event-0",), ("event-1",)
        ]


def test_pending_create_response_survives_process_exit_before_native_binding(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    ctx = multiprocessing.get_context("spawn")
    child = ctx.Process(target=_persist_provisional_response_then_exit, args=(str(path),))
    child.start()
    child.join(timeout=15)
    if child.is_alive():
        child.terminate()
        child.join(timeout=5)
    assert child.exitcode == 0

    recovered = open_registry(path)
    recovered.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    assert recovered.reconcile_native_thread("client-1", "native-1", "title", "codex", "inventory",
                                             observed_utc=OBSERVED_UTC) == "BOUND"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT native_thread_id FROM threads WHERE provisional_client_key='client-1'").fetchone() == ("native-1",)


def test_observe_git_worktree_is_unmanaged_and_path_only(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    registry.bind_repository("repo-1", common, "origin", repo)
    worker = tmp_path / "worker"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-qb", "worker", str(worker)], check=True)
    head = subprocess.check_output(["git", "-C", str(worker), "rev-parse", "HEAD"], text=True).strip()
    observed = "2026-11-17T10:20:00Z"

    registry.observe_git_worktree(worker, common, "refs/heads/worker", head,
                                  "git worktree list --porcelain", "2026-11-17T10:21:00Z")
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET status='PRESENT_DIRTY_PRESERVED'")
    registry.observe_git_worktree(worker, common, "refs/heads/worker", head,
                                  "git worktree list --porcelain", observed)

    with registry._connect() as db:
        worktree = db.execute("SELECT kind,disposable_registered,branch_ref,head_sha FROM worktrees").fetchone()
        counts = db.execute("SELECT COUNT(*) FROM events WHERE event_type='GIT_WORKTREE_OBSERVED'").fetchone()[0]
        threads = db.execute("SELECT COUNT(*) FROM threads").fetchone()[0]
    assert tuple(worktree) == ("DISCOVERED_UNMANAGED", 0, "refs/heads/worker", head)
    assert counts == 2
    assert threads == 0
    assert registry.inventory()[0]["status"] == "PRESENT_DIRTY_PRESERVED"


def test_verified_present_batch_only_promotes_unknown_status(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    registry.bind_repository("repo-1", common, "origin", repo)
    worker = tmp_path / "worker"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-qb", "worker", str(worker)], check=True)
    head = subprocess.check_output(["git", "-C", str(worker), "rev-parse", "HEAD"], text=True).strip()
    worktree_id = registry.observe_git_worktree_batch(
        [(worker, "refs/heads/worker", head, False)], common, "git.worktree.list", OBSERVED_UTC
    )[0]
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET status='PRESENT_BLOCKED_CLEAN' WHERE worktree_id=?", (worktree_id,))
    registry.observe_git_worktree_batch(
        [(worker, "refs/heads/worker", head, False)], common, "git.worktree.list", "2026-11-17T10:21:00Z"
    )
    assert registry.inventory()[0]["status"] == "PRESENT_BLOCKED_CLEAN"


def test_observe_git_worktree_rejects_wrong_common_dir(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    repo = tmp_path / "repo"
    other = tmp_path / "other"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    wrong = Path(subprocess.check_output(
        ["git", "-C", str(other), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    registry.bind_repository("repo-1", common, "origin", repo)
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    with pytest.raises(ValueError, match="metadata does not match"):
        registry.observe_git_worktree(repo, wrong, "refs/heads/" + subprocess.check_output(
            ["git", "-C", str(repo), "branch", "--show-current"], text=True).strip(),
            head, "git", "2026-11-17T10:20:00Z")

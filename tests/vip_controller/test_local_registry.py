import sqlite3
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
                           "b" * 40, False)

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
                           "b" * 40, False)
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False)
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
                           "b" * 40, False)

    with pytest.raises(ValueError, match="classification"):
        registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                               "b" * 40, True)


def test_reopened_registry_can_bind_worktree_with_explicit_repository(tmp_path: Path) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    reopened = open_registry(path)
    candidate = tmp_path / "worker"
    candidate.mkdir()

    reopened.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, repo_id="repo-1")

    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1

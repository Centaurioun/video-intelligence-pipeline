import json
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import open_registry
from scripts.vip_controller.registry_cli import main


def test_inventory_is_read_only_and_never_removes_registered_paths(tmp_path: Path, capsys) -> None:
    path = tmp_path / "registry.sqlite3"
    registry = open_registry(path)
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    candidate = tmp_path / "worker"
    candidate.mkdir()
    registry.bind_worktree("worker-1", candidate, tmp_path / "repo/.git", "worker", "a" * 40,
                           "b" * 40, False, observed_utc="2026-11-17T00:00:00Z", repo_id="repo-1")

    assert main(["inventory"], registry=registry) == 0

    assert json.loads(capsys.readouterr().out)[0]["status"] == "PRESENT"
    assert candidate.exists()


def test_remove_requires_an_approved_plan(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(SystemExit):
        main(["remove"], registry=registry)


def test_removal_fails_closed_without_fresh_owner_evidence(tmp_path: Path, capsys) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    worker = tmp_path / "worker"
    worker.mkdir()
    registry.bind_worktree("thread-1", worker, common, "worker", "base", "head", True,
                           observed_utc="2026-11-17T00:00:00Z", creation_run_id="run-1")

    with pytest.raises(SystemExit):
        main(["remove", "--approved-plan-id", "plan-1"], registry=registry)
    assert worker.exists()
    assert "fail-closed" in capsys.readouterr().err


def test_cli_uses_only_h0_pinned_registry(monkeypatch, tmp_path: Path, capsys) -> None:
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry_path = common / "vip-local" / "registry.sqlite3"
    registry = open_registry(registry_path)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    monkeypatch.setenv("VIP_CONTROL_GIT_COMMON_DIR", str(common))
    monkeypatch.setenv("VIP_CONTROL_REGISTRY_PATH", str(registry_path))

    assert main(["inventory"]) == 0
    assert json.loads(capsys.readouterr().out) == []

    elsewhere = tmp_path / "other.sqlite3"
    monkeypatch.setenv("VIP_CONTROL_REGISTRY_PATH", str(elsewhere))
    with pytest.raises(SystemExit):
        main(["inventory"])


def test_record_commands_capture_thread_worktree_activity_and_archive(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    worker = tmp_path / "worker"
    worker.mkdir()

    assert main(["record-thread", "--thread-key", "thread-1", "--native-id", "native-1",
                 "--title", "Worker", "--host", "codex", "--observed-source", "thread inventory"], registry=registry) == 0
    assert main(["record-worktree", "--thread-key", "thread-1", "--path", str(worker),
                 "--common-dir", str(common), "--branch", "worker", "--base", "base", "--head", "head",
                 "--observed-utc", "2026-11-17T00:00:00Z", "--creation-run-id", "run-1"], registry=registry) == 0
    assert main(["record-activity", "--thread-key", "thread-1", "--status", "idle",
                 "--observed-source", "thread inventory"], registry=registry) == 0
    assert main(["record-archive", "--thread-key", "thread-1", "--status", "ARCHIVED",
                 "--observed-source", "thread inventory"], registry=registry) == 0

    with registry._connect() as db:
        row = db.execute("SELECT actual_title,host_kind,activity_state,archive_state,worktree_id FROM threads").fetchone()
        worktree = db.execute("SELECT absolute_canonical_path,git_common_dir,branch_ref,base_sha,head_sha FROM worktrees").fetchone()
    assert tuple(row[:4]) == ("Worker", "codex", "idle", "ARCHIVED")
    assert row[4] is not None
    assert tuple(worktree) == (str(worker.resolve()), str(common.resolve()), "worker", "base", "head")


def test_plan_remove_cli_never_removes_paths(tmp_path: Path, capsys) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    worker = tmp_path / "worker"
    worker.mkdir()
    registry.bind_worktree("thread-1", worker, common, "worker", "base", "head", True,
                           observed_utc="2026-11-17T00:00:00Z", creation_run_id="run-1")
    with registry._connect() as db:
        db.execute("UPDATE worktrees SET status='COMPLETED'")

    assert main(["plan-remove", "--completed", "--plan-id", "plan-1",
                 "--observed-utc", "2026-11-17T00:00:00Z"], registry=registry) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["candidates"][0]["disposition"] == "PRESERVED_PENDING_EXPLICIT_APPROVAL"
    assert worker.exists()

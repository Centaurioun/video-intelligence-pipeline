import json
import sqlite3
import subprocess
import io
from pathlib import Path

import pytest

from scripts.vip_controller.local_registry import open_registry
from scripts.vip_controller.registry_cli import main


def test_reconcile_reads_json_and_prints_only_sanitized_counts(tmp_path: Path, monkeypatch, capsys) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", tmp_path / "repo/.git", "origin", tmp_path / "repo")
    monkeypatch.setattr("scripts.vip_controller.registry_cli.sys.stdin", io.StringIO(json.dumps({
        "threads": [{"id": "native-secret", "kind": "codex", "projectId": "repo-1",
                     "status": "idle", "title": "Sensitive title"}]
    })))
    assert main(["reconcile", "--observed-source", "codex_app.list_threads",
                 "--observed-utc", "2026-11-17T10:11:12Z"], registry=registry) == 0
    output = capsys.readouterr().out
    assert json.loads(output) == {"threads_observed": 1, "worktrees_observed": 0}
    assert "native-secret" not in output and "Sensitive title" not in output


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
    assert "TRUSTED_OWNER_APPROVAL_PROVIDER_UNAVAILABLE" in capsys.readouterr().err


def test_cli_uses_only_h0_pinned_registry(monkeypatch, tmp_path: Path, capsys) -> None:
    admin = tmp_path / "admin"
    admin.mkdir()
    subprocess.run(["git", "-C", str(admin), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(admin), "remote", "add", "origin",
                    "https://example.invalid/registry.git"], check=True)
    common = admin / ".git"
    registry_path = common / "vip-local" / "registry.sqlite3"
    registry = open_registry(registry_path)
    registry.bind_repository("repo-1", common, "https://example.invalid/registry.git", admin)
    monkeypatch.setenv("VIP_CONTROL_GIT_COMMON_DIR", str(common))
    monkeypatch.setenv("VIP_CONTROL_REGISTRY_PATH", str(registry_path))

    assert main(["inventory"]) == 0
    assert json.loads(capsys.readouterr().out) == []

    elsewhere = tmp_path / "other.sqlite3"
    monkeypatch.setenv("VIP_CONTROL_REGISTRY_PATH", str(elsewhere))
    with pytest.raises(SystemExit):
        main(["inventory"])


def test_import_git_worktrees_records_unmanaged_paths_without_threads(tmp_path: Path, capsys) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    worker = tmp_path / "worker"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-qb", "worker", str(worker)], check=True)
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    assert main(["import-git-worktrees", "--observed-source", "git.worktree.list",
                 "--observed-utc", "2026-11-17T10:20:00Z"], registry=registry) == 0

    assert json.loads(capsys.readouterr().out) == {"worktrees_observed": 2}
    rows = registry.inventory()
    assert {row["absolute_canonical_path"] for row in rows} == {str(repo.resolve()), str(worker.resolve())}
    assert all(row["kind"] == "DISCOVERED_UNMANAGED" and row["disposable_registered"] == 0 for row in rows)
    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM threads").fetchone()[0] == 0


def test_import_git_worktrees_records_real_prunable_entry_as_unknown(tmp_path: Path, capsys) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    stale = tmp_path / "generated-prunable"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-qb", "stale", str(stale)], check=True)
    head = subprocess.check_output(["git", "-C", str(stale), "rev-parse", "HEAD"], text=True).strip()
    branch = subprocess.check_output(["git", "-C", str(stale), "symbolic-ref", "-q", "HEAD"], text=True).strip()
    import shutil
    shutil.rmtree(stale)  # generated temporary worktree only
    listing = subprocess.check_output(["git", "-C", str(repo), "worktree", "list", "--porcelain"], text=True)
    assert "prunable" in listing
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)

    assert main(["import-git-worktrees", "--observed-source", "git.worktree.list",
                 "--observed-utc", "2026-11-17T10:20:00Z"], registry=registry) == 0

    row = next(item for item in registry.inventory() if item["absolute_canonical_path"] == str(stale))
    assert row["status"] == "UNKNOWN"
    assert row["kind"] == "DISCOVERED_UNMANAGED" and row["disposable_registered"] == 0
    assert row["head_sha"] == head and row["branch_ref"] == branch
    assert not stale.exists()
    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM threads").fetchone()[0] == 0
        event_count = db.execute("SELECT COUNT(*) FROM events WHERE event_type='GIT_WORKTREE_OBSERVED'").fetchone()[0]
    assert main(["import-git-worktrees", "--observed-source", "git.worktree.list",
                 "--observed-utc", "2026-11-17T10:20:00Z"], registry=registry) == 0
    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM events WHERE event_type='GIT_WORKTREE_OBSERVED'").fetchone()[0] == event_count
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-fq", str(stale), "stale"], check=True)
    assert main(["import-git-worktrees", "--observed-source", "git.worktree.list",
                 "--observed-utc", "2026-11-17T10:21:00Z"], registry=registry) == 0
    row = next(item for item in registry.inventory() if item["absolute_canonical_path"] == str(stale))
    assert row["status"] == "PRESENT"
    assert row["kind"] == "DISCOVERED_UNMANAGED" and row["disposable_registered"] == 0


def test_import_git_worktrees_invalid_last_record_writes_nothing(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Registry Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "registry@example.invalid"], check=True)
    (repo / "README.md").write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)
    common = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip())
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    registry = open_registry(tmp_path / "registry.sqlite3")
    registry.bind_repository("repo-1", common, "origin", repo)
    original = subprocess.check_output
    branch = original(["git", "-C", str(repo), "symbolic-ref", "-q", "HEAD"], text=True).strip()
    def worktree_listing(args, **kwargs):
        if args[-3:] == ["worktree", "list", "--porcelain"]:
            return (f"worktree {repo}\nHEAD {head}\nbranch {branch}\n\n"
                    f"worktree {tmp_path / 'prunable'}\nHEAD {head}\nbranch refs/heads/prunable\n\n")
        return original(args, **kwargs)
    monkeypatch.setattr("scripts.vip_controller.registry_cli.subprocess.check_output", worktree_listing)

    with pytest.raises((ValueError, FileNotFoundError)):
        main(["import-git-worktrees", "--observed-source", "test", "--observed-utc", "2026-11-17T10:20:00Z"], registry=registry)

    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM worktrees").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM events WHERE event_type='GIT_WORKTREE_OBSERVED'").fetchone()[0] == 0


def test_record_commands_capture_thread_worktree_activity_and_archive(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    worker = tmp_path / "worker"
    worker.mkdir()

    observed_utc = "2026-11-17T10:11:12Z"
    source = "codex_app.list_threads"
    assert main(["record-thread", "--thread-key", "thread-1", "--native-id", "native-1",
                 "--title", "Worker", "--host", "codex", "--observed-source", source,
                 "--observed-utc", observed_utc], registry=registry) == 0
    assert main(["record-worktree", "--thread-key", "thread-1", "--path", str(worker),
                 "--common-dir", str(common), "--branch", "worker", "--base", "base", "--head", "head",
                 "--observed-source", "git.rev_parse",
                 "--observed-utc", "2026-11-17T00:00:00Z", "--creation-run-id", "run-1"], registry=registry) == 0
    assert main(["record-activity", "--thread-key", "thread-1", "--status", "idle",
                 "--observed-source", source, "--observed-utc", observed_utc], registry=registry) == 0
    assert main(["record-archive", "--thread-key", "thread-1", "--status", "ARCHIVED",
                 "--observed-source", source, "--observed-utc", observed_utc], registry=registry) == 0

    with registry._connect() as db:
        row = db.execute("SELECT actual_title,host_kind,activity_state,archive_state,worktree_id,last_observed_at FROM threads").fetchone()
        worktree = db.execute("SELECT absolute_canonical_path,git_common_dir,branch_ref,base_sha,head_sha FROM worktrees").fetchone()
        observations = db.execute("SELECT observed_utc,details_json FROM events WHERE event_type IN "
                                  "('NATIVE_THREAD_BOUND','THREAD_ACTIVITY_OBSERVED','ARCHIVE_OBSERVED')").fetchall()
        worktree_event = db.execute("SELECT details_json FROM events WHERE event_type='WORKTREE_BOUND'").fetchone()
    assert tuple(row[:4]) == ("Worker", "codex", "idle", "ARCHIVED")
    assert row[5] == observed_utc
    assert all(item[0] == observed_utc and json.loads(item[1])["observed_source"] == source
               for item in observations)
    assert row[4] is not None
    assert tuple(worktree) == (str(worker.resolve()), str(common.resolve()), "worker", "base", "head")
    assert json.loads(worktree_event[0])["observed_source"] == "git.rev_parse"


def test_associate_existing_thread_preserves_worktree_classification(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    common = tmp_path / "admin" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    worker = tmp_path / "protected"
    worker.mkdir()
    registry.bind_native_thread("thread-owner", "native-1", "owner", "codex", "Codex",
                                observed_utc="2026-11-17T10:00:00Z")
    registry.bind_worktree("thread-owner", worker, common, "admin", "base", "head", False,
                           observed_utc="2026-11-17T10:00:00Z", observed_source="git.rev_parse",
                           creation_run_id="historical-run")
    with registry._connect() as db:
        row = db.execute("SELECT worktree_id FROM worktrees").fetchone()
        worktree_id = row[0]
        db.execute("UPDATE worktrees SET kind='ADMIN',status='PRESENT_DIRTY_PRESERVED',"
                    "disposable_registered=0,creation_run_id='protected-run'")
    registry.bind_native_thread("thread-new", "native-2", "new", "codex", "Codex",
                                observed_utc="2026-11-17T10:00:00Z")

    source = "codex_app.list_threads+git.rev_parse"
    assert main(["associate-thread-worktree", "--thread-key", "thread-new",
                 "--worktree-id", worktree_id, "--observed-source", source,
                 "--observed-utc", "2026-11-17T10:11:12Z"], registry=registry) == 0
    assert main(["associate-thread-worktree", "--thread-key", "thread-new",
                 "--worktree-id", worktree_id, "--observed-source", source,
                 "--observed-utc", "2026-11-17T10:11:12Z"], registry=registry) == 0

    with registry._connect() as db:
        thread = db.execute("SELECT worktree_id FROM threads WHERE thread_key='thread-new'").fetchone()
        classification = db.execute("SELECT kind,status,disposable_registered,creation_run_id "
                                     "FROM worktrees WHERE worktree_id=?", (worktree_id,)).fetchone()
        event = db.execute("SELECT COUNT(*),details_json FROM events WHERE event_type=?",
                           ("THREAD_WORKTREE_ASSOCIATED",)).fetchone()
    assert thread[0] == worktree_id
    assert tuple(classification) == ("ADMIN", "PRESENT_DIRTY_PRESERVED", 0, "protected-run")
    assert event[0] == 1
    assert json.loads(event[1])["observed_source"] == source
    assert worker.exists()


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


def test_remove_cli_is_disabled_without_a_trusted_owner_provider(tmp_path: Path, capsys) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(SystemExit):
        main(["remove", "--approved-plan-id", "plan-1"], registry=registry)

    assert "TRUSTED_OWNER_APPROVAL_PROVIDER_UNAVAILABLE" in capsys.readouterr().err


def test_approve_remove_command_is_not_exposed(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")

    with pytest.raises(SystemExit):
        main(["approve-remove", "--plan-id", "plan-1", "--worktree-id", "w1",
              "--owner-instruction-ref", "arbitrary-string", "--observed-utc", "2026-11-17T00:00:00Z"],
             registry=registry)

    with registry._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM events WHERE event_type='WORKTREE_REMOVAL_APPROVAL'").fetchone()[0] == 0


def test_cli_refuses_origin_mismatch_before_schema_migration(monkeypatch, tmp_path: Path, capsys) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", "https://example.invalid/actual.git"], check=True)
    common = repo / ".git"
    registry_path = common / "vip-local" / "registry.sqlite3"
    registry = open_registry(registry_path)
    registry.bind_repository("repo-1", common, "https://example.invalid/wrong.git", repo)
    with registry._connect() as db:
        db.execute("PRAGMA user_version=2")
    monkeypatch.setenv("VIP_CONTROL_GIT_COMMON_DIR", str(common))
    monkeypatch.setenv("VIP_CONTROL_REGISTRY_PATH", str(registry_path))

    with pytest.raises(SystemExit):
        main(["inventory"])

    assert "repository/origin binding" in capsys.readouterr().err
    with sqlite3.connect(registry_path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2


def test_remove_cli_preserves_candidate_without_approval(tmp_path: Path) -> None:
    registry = open_registry(tmp_path / "registry.sqlite3")
    worker = tmp_path / "worker"
    worker.mkdir()
    common = tmp_path / "repo" / ".git"
    common.mkdir(parents=True)
    registry.bind_repository("repo-1", common, "origin", common.parent)
    registry.bind_worktree("thread-1", worker, common, "worker", "base", "head", False,
                           observed_utc="2026-11-17T00:00:00Z")

    with pytest.raises(SystemExit):
        main(["remove", "--approved-plan-id", "plan-1"], registry=registry)

    assert worker.exists()

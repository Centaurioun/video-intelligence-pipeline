import os
import subprocess
from pathlib import Path

import pytest

from scripts.vip_controller.worktree_lifecycle import (
    RemovalEvidence,
    assess_removal,
    inventory_worktrees,
    remove_eligible,
    tree_size_bytes,
)


def git(path: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def repo(tmp_path: Path) -> tuple[Path, Path, str]:
    root = tmp_path / "managed"
    root.mkdir()
    main = tmp_path / "repo"
    main.mkdir()
    git(main, "init", "-q")
    git(main, "config", "user.email", "test@example.invalid")
    git(main, "config", "user.name", "Test")
    (main / "tracked.txt").write_text("tracked\n")
    (main / ".gitignore").write_text("ignored.bin\n")
    git(main, "add", "tracked.txt", ".gitignore")
    git(main, "commit", "-qm", "initial")
    head = git(main, "rev-parse", "HEAD")
    candidate = root / "worker"
    git(main, "worktree", "add", "-qb", "worker", str(candidate), head)
    return main, candidate, head


def evidence(path: Path | None = None, head: str | None = None, **changes: object) -> RemovalEvidence:
    values = dict(
        disposable_registered=True,
        registration_run_id="run-1",
        registered_path=path,
        registered_head=head,
        authorization_run_id="run-1",
        expected_run_id="run-1",
        authorized_path=path,
        authorized_head=head,
        exact_authorization=True,
        inactive_thread=True,
        inactive_process=True,
        no_active_lease=True,
        commits_remotely_reachable=True,
        evidence_remotely_reachable=True,
        recovery_proof_passed=True,
    )
    values.update(changes)
    return RemovalEvidence(**values)


def test_inventory_is_read_only_and_reports_status_and_size(tmp_path: Path) -> None:
    main, candidate, head = repo(tmp_path)
    (candidate / "untracked.bin").write_bytes(b"abc")
    before = (candidate / "untracked.bin").read_bytes()

    rows = inventory_worktrees(main, tmp_path / "managed")

    row = next(item for item in rows if item.path == candidate)
    assert row.head == head
    assert row.dirty
    assert row.untracked
    assert row.size_bytes >= 3
    assert (candidate / "untracked.bin").read_bytes() == before


def test_unregistered_and_dirty_worktrees_are_preserved(tmp_path: Path) -> None:
    main, candidate, head = repo(tmp_path)
    (candidate / "tracked.txt").write_text("modified\n")

    report = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head))

    assert not report.eligible
    assert any("dirty" in reason for reason in report.reasons)
    assert (candidate / "tracked.txt").read_text() == "modified\n"
    clean = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head, disposable_registered=False))
    assert not clean.eligible
    assert "not explicitly registered disposable" in clean.reasons


def test_ignored_files_also_block_removal(tmp_path: Path) -> None:
    _, candidate, _ = repo(tmp_path)
    head = git(candidate, "rev-parse", "HEAD")
    (candidate / "ignored.bin").write_bytes(b"keep me")

    report = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head))

    assert not report.eligible
    assert any("dirty" in reason for reason in report.reasons)
    assert (candidate / "ignored.bin").exists()


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"exact_authorization": False}, "exact authorization missing"),
        ({"authorization_run_id": "other"}, "run authorization mismatch"),
        ({"inactive_thread": False}, "thread still active or unknown"),
        ({"inactive_process": False}, "process still active or unknown"),
        ({"no_active_lease": False}, "active or unknown lease"),
        ({"commits_remotely_reachable": False}, "candidate commits are not remotely reachable"),
        ({"evidence_remotely_reachable": False}, "evidence is not remotely reachable"),
        ({"recovery_proof_passed": False}, "recovery proof missing or failed"),
    ],
)
def test_all_proofs_are_required(tmp_path: Path, change: dict, reason: str) -> None:
    _, candidate, head = repo(tmp_path)

    report = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head, **change))

    assert not report.eligible
    assert reason in report.reasons


def test_symlink_candidate_is_refused(tmp_path: Path) -> None:
    _, candidate, head = repo(tmp_path)
    alias = tmp_path / "managed" / "alias"
    alias.symlink_to(candidate, target_is_directory=True)

    report = assess_removal(alias, tmp_path / "managed", head, evidence(alias, head))

    assert not report.eligible
    assert "candidate path is a symlink" in report.reasons


def test_head_mismatch_and_immediate_revalidation_preserve_candidate(tmp_path: Path) -> None:
    main, candidate, head = repo(tmp_path)
    stale = assess_removal(candidate, tmp_path / "managed", "0" * 40, evidence(candidate, "0" * 40))
    assert not stale.eligible
    assert "HEAD mismatch" in stale.reasons

    report = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head))
    with pytest.raises(RuntimeError, match="revalidation failed"):
        remove_eligible(report, lambda: evidence(candidate, head, inactive_process=False))
    assert candidate.exists()
    assert str(candidate) in git(main, "worktree", "list")


def test_removal_uses_only_non_force_git_worktree_remove(tmp_path: Path) -> None:
    main, candidate, head = repo(tmp_path)
    report = assess_removal(candidate, tmp_path / "managed", head, evidence(candidate, head))

    receipt = remove_eligible(report, lambda: evidence(candidate, head))

    assert receipt.command == ("git", "worktree", "remove", "--", str(candidate))
    assert receipt.path == candidate
    assert receipt.head == head
    assert receipt.removed
    assert not candidate.exists()
    assert "worker" in git(main, "branch", "--list")


def test_disk_accounting_counts_files_without_following_symlinks(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    root.mkdir()
    (root / "data").write_bytes(b"12345")
    external = tmp_path / "outside"
    external.write_bytes(b"secret-size-is-not-included")
    (root / "link").symlink_to(external)

    assert tree_size_bytes(root) == 5
    assert os.path.islink(root / "link")

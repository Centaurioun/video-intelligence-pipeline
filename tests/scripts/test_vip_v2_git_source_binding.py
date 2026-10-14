from __future__ import annotations

import subprocess
import os
from dataclasses import replace

import pytest

from vip_v2_portfolio.git_source_binding import GitSourceExpectation, measure_git_source


def git(path, *args):
    env = dict(os.environ)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX"):
        env.pop(key, None)
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True, text=True, shell=False, env=env).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    git(tmp_path, "init", "-q", str(path))
    git(path, "config", "user.email", "synthetic@example.invalid")
    git(path, "config", "user.name", "Synthetic")
    (path / "source.txt").write_text("synthetic\n")
    git(path, "add", "source.txt")
    git(path, "commit", "-qm", "synthetic initial")
    return path


def expected(path):
    head = git(path, "rev-parse", "HEAD")
    return GitSourceExpectation(
        repository_root=str(path), head_commit=head, head_tree=git(path, "rev-parse", "HEAD^{tree}"),
        branch=git(path, "symbolic-ref", "--short", "HEAD"), ref_target=head,
        expected_source_identity="synthetic-source-v1", git_dir=str((path / ".git").resolve()),
    )


def test_clean_named_branch_measures_exact_local_source(repo):
    got = measure_git_source(expected(repo))
    assert got.status == "MEASURED"
    assert got.repository_root == str(repo.resolve())
    assert got.git_dir == str((repo / ".git").resolve())
    assert got.worktree_identity == f"{got.git_dir}::{got.git_dir}"
    assert got.head_commit == expected(repo).head_commit
    assert got.head_tree == expected(repo).head_tree
    assert got.branch == "master" or got.branch == "main"
    assert got.ref_target == got.head_commit
    assert got.clean is True and got.has_untracked is False
    assert got.expected_source_identity == "synthetic-source-v1"
    assert got.evidence == "MEASURED" and got.grant_eligible is False


def test_detached_head_refused(repo):
    exp = expected(repo)
    git(repo, "checkout", "--detach", "HEAD")
    got = measure_git_source(exp)
    assert got.status == "REFUSED_DETACHED_HEAD", got


@pytest.mark.parametrize("untracked", [False, True])
def test_dirty_or_untracked_worktree_refused(repo, untracked):
    if untracked:
        (repo / "untracked.txt").write_text("x")
    else:
        (repo / "source.txt").write_text("changed\n")
    got = measure_git_source(expected(repo))
    assert got.status == "REFUSED_DIRTY_WORKTREE"
    assert got.clean is False
    assert got.has_untracked is untracked


@pytest.mark.parametrize("field", ["head_commit", "head_tree", "ref_target"])
def test_stale_expected_identity_refused(repo, field):
    exp = expected(repo)
    wrong = "0" * 40 if getattr(exp, field) != "0" * 40 else "1" * 40
    assert measure_git_source(replace(exp, **{field: wrong})).status == "REFUSED_STALE_OR_MISMATCHED_SOURCE"


def test_mismatched_root_and_git_directory_refused(repo, tmp_path):
    exp = expected(repo)
    other = tmp_path / "other"
    other.mkdir()
    assert measure_git_source(replace(exp, repository_root=str(other))).status == "REFUSED_GIT_MEASUREMENT"
    assert measure_git_source(replace(exp, git_dir=str(other))).status == "REFUSED_WORKTREE_IDENTITY"


@pytest.mark.parametrize("field,value", [("head_commit", "HEAD"), ("head_tree", "--help"), ("ref_target", "refs/heads/main"), ("branch", "--upload-pack=evil")])
def test_bad_expected_values_refused_before_git_invocation(repo, field, value):
    assert measure_git_source(replace(expected(repo), **{field: value})).status == "REFUSED_BAD_EXPECTATION"


def test_no_caller_value_can_become_a_git_command_argument(repo, monkeypatch):
    import vip_v2_portfolio.git_source_binding as binding

    calls = []
    real_run = binding.subprocess.run
    def record(argv, **kwargs):
        calls.append(argv)
        return real_run(argv, **kwargs)
    monkeypatch.setattr(binding.subprocess, "run", record)
    assert measure_git_source(replace(expected(repo), expected_source_identity="caller; --upload-pack=bad")).status == "MEASURED"
    assert all("caller; --upload-pack=bad" not in argv for argv in calls)
    assert all(argv[0] == "git" and "--upload-pack=bad" not in argv for argv in calls)


def test_status_disables_configured_fsmonitor_helper(repo, tmp_path):
    marker = tmp_path / "fsmonitor-ran"
    helper = tmp_path / "fsmonitor.sh"
    helper.write_text(f"#!/bin/sh\ntouch '{marker}'\necho token\n")
    helper.chmod(0o755)
    git(repo, "config", "core.fsmonitor", str(helper))
    got = measure_git_source(expected(repo))
    assert got.status == "MEASURED"
    assert not marker.exists()


def test_unexpected_symbolic_ref_failure_is_generic_refusal(repo, monkeypatch):
    import vip_v2_portfolio.git_source_binding as binding
    exp = expected(repo)
    real_run = binding.subprocess.run

    def fail_symbolic_ref(argv, **kwargs):
        if "symbolic-ref" in argv:
            return subprocess.CompletedProcess(argv, 128, "", "unexpected config/helper failure")
        return real_run(argv, **kwargs)

    monkeypatch.setattr(binding.subprocess, "run", fail_symbolic_ref)
    assert measure_git_source(exp).status == "REFUSED_GIT_MEASUREMENT"


def test_symlink_root_is_normalized_and_bound_to_target(repo, tmp_path):
    link = tmp_path / "repo-link"
    link.symlink_to(repo, target_is_directory=True)
    got = measure_git_source(replace(expected(repo), repository_root=str(link)))
    assert got.status == "MEASURED"
    assert got.repository_root == str(repo.resolve())

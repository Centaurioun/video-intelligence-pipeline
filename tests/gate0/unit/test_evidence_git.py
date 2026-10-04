"""Task 4 Git evidence plumbing regressions."""
from __future__ import annotations

from dataclasses import replace
import inspect
import os
from pathlib import Path
import subprocess

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import AuthorityTuple, EvidenceDagError
from gate0.feasibility import macos_stage_b_evidence_git as gitmod
from gate0.feasibility.macos_stage_b_evidence_git import (
    _validate_verified_repository_context,
    derive_generation_identity,
    read_blob_at,
    verify_repository_context,
)


class TmpGitRepo:
    def __init__(self, root: Path):
        self.root = root
        self.env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
                    "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
        self._git("init", "-q")
        self._git("checkout", "-q", "-b", "main")
        (root / "controller.json").write_text("{}")
        self._git("add", "controller.json")
        self._git("commit", "-q", "-m", "base")
        self.head_commit = self._git("rev-parse", "HEAD").decode().strip()
        self.base_commit = self.head_commit

    def _git(self, *args):
        return subprocess.run(("git", *args), cwd=self.root, env=self.env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def commit_file(self, name: str, data: bytes) -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self._git("add", name)
        self._git("commit", "-q", "-m", name)
        self.head_commit = self._git("rev-parse", "HEAD").decode().strip()
        return self.head_commit

    def write_worktree(self, name: str, data: bytes):
        (self.root / name).write_bytes(data)


@pytest.fixture
def evidence_dag_tmp_git_repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    return TmpGitRepo(root)


@pytest.fixture(autouse=True)
def _synthetic_repository_root(evidence_dag_tmp_git_repo, monkeypatch):
    monkeypatch.setattr(gitmod, "_discover_repository_root_from_module_location",
                        lambda: evidence_dag_tmp_git_repo.root)


def _authority(base: str) -> AuthorityTuple:
    root = gitmod._discover_repository_root_from_module_location()
    blob = subprocess.run(("git", "rev-parse", f"{base}:controller.json"), cwd=root,
                          check=True, stdout=subprocess.PIPE).stdout.decode().strip()
    return AuthorityTuple(base, blob, blob, blob, 1)


def test_blob_read_uses_committed_object_not_worktree(evidence_dag_tmp_git_repo):
    commit = evidence_dag_tmp_git_repo.commit_file("x.txt", b"committed")
    evidence_dag_tmp_git_repo.write_worktree("x.txt", b"mutated")
    assert read_blob_at(commit, "x.txt") == b"committed"


def test_generation_identity_enumeration_is_distinct(evidence_dag_tmp_git_repo):
    repo = evidence_dag_tmp_git_repo
    first = repo.commit_file("S10/result-manifest.json", b'{"generation_identity":"' + b"a" * 64 + b'"}')
    second = repo.commit_file("S10/result-manifest.json", b'{"generation_identity":"' + b"b" * 64 + b'"}')
    assert gitmod.reachable_committed_generation_identities(second) == ("a" * 64, "b" * 64)
    assert gitmod.reachable_committed_generation_identities(first) == ("a" * 64,)
    repo.commit_file("S10/result-manifest.json", b'{"generation_identity":"' + b"c" * 64 + b'"}')
    unreferenced_evaluation = repo.head_commit
    repo._git("update-ref", "refs/heads/main", repo.base_commit)
    assert gitmod.reachable_committed_generation_identities(unreferenced_evaluation) == (
        "a" * 64, "b" * 64, "c" * 64,
    )

    repo._git("checkout", "-q", "-b", "mainline")
    repo.commit_file("S10/result-manifest.json", b'{"generation_identity":"' + b"d" * 64 + b'"}')
    repo._git("checkout", "-q", "-b", "side", repo.base_commit)
    repo.commit_file("S10/result-manifest.json", b'{"generation_identity":"' + b"e" * 64 + b'"}')
    repo._git("checkout", "-q", "mainline")
    repo._git("merge", "--no-ff", "-s", "ours", "side", "-m", "merge side history")
    merged_evaluation = repo._git("rev-parse", "HEAD").decode().strip()
    assert gitmod.reachable_committed_generation_identities(merged_evaluation) == (
        "d" * 64, "e" * 64,
    )


def test_repository_root_discovery_leaf_is_private_zero_argument():
    assert tuple(inspect.signature(gitmod._discover_repository_root_from_module_location).parameters) == ()


def test_verified_repository_context_has_no_raw_root_selector():
    assert tuple(inspect.signature(verify_repository_context).parameters) == ("authority", "evaluation_commit")


def test_verified_context_uses_real_verifier_at_exact_s7_commit(evidence_dag_tmp_git_repo, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    s7 = repo.commit_file("S7.json", b"anchor")
    ctx = verify_repository_context(_authority(repo.base_commit), s7)
    assert ctx.canonical_root == repo.root
    assert ctx.evaluation_commit == s7


def test_verified_repository_context_copy_is_rejected(evidence_dag_tmp_git_repo, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    evaluation = repo.commit_file("S7.json", b"anchor")
    ctx = verify_repository_context(_authority(repo.base_commit), evaluation)
    with pytest.raises(EvidenceDagError):
        _validate_verified_repository_context(replace(ctx))


def test_verified_repository_context_manual_reconstruction_rejected(evidence_dag_tmp_git_repo, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    evaluation = repo.commit_file("S7.json", b"anchor")
    ctx = verify_repository_context(_authority(repo.base_commit), evaluation)
    with pytest.raises(EvidenceDagError):
        _validate_verified_repository_context(type(ctx)(*(getattr(ctx, f) for f in ctx.__dataclass_fields__)))


def test_verified_repository_context_alternate_clean_root_rejected(evidence_dag_tmp_git_repo, tmp_path, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    evaluation = repo.commit_file("S7.json", b"anchor")
    ctx = verify_repository_context(_authority(repo.base_commit), evaluation)
    _validate_verified_repository_context(ctx)
    other_root = tmp_path / "other"
    other_root.mkdir()
    other = TmpGitRepo(other_root)
    monkeypatch.setattr(gitmod, "_discover_repository_root_from_module_location", lambda: other.root)
    with pytest.raises(EvidenceDagError):
        _validate_verified_repository_context(ctx)


def test_verified_repository_context_symlinked_root_rejected(evidence_dag_tmp_git_repo, tmp_path, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    link = tmp_path / "repo-link"
    link.symlink_to(repo.root, target_is_directory=True)
    monkeypatch.setattr(gitmod, "_discover_repository_root_from_module_location", lambda: link)
    with pytest.raises(EvidenceDagError):
        verify_repository_context(_authority(repo.head_commit), repo.head_commit)


def test_verified_repository_context_path_replacement_rejected_before_git_leaf(evidence_dag_tmp_git_repo, monkeypatch):
    repo = evidence_dag_tmp_git_repo
    evaluation = repo.commit_file("S7.json", b"anchor")
    ctx = verify_repository_context(_authority(repo.base_commit), evaluation)
    moved = repo.root.with_name("moved")
    repo.root.rename(moved)
    repo.root.mkdir()
    with pytest.raises(EvidenceDagError):
        _validate_verified_repository_context(ctx)

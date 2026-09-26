"""Task 7 exact S7 anchor and registered S1 lineage regressions."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import (
    AnchoredBlob, AuthorityTuple, EvidenceDagError, FrozenArtifact, S7AnchorCreateResult,
)
from gate0.feasibility import macos_stage_b_evidence_git as gitmod
from gate0.feasibility import macos_stage_b_evidence_anchor as anchormod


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
        self.base = self._git("rev-parse", "HEAD").decode().strip()

    def _git(self, *args):
        return subprocess.run(("git", *args), cwd=self.root, env=self.env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def commit_artifacts(self, artifacts):
        for item in artifacts:
            (self.root / item.repository_path).write_bytes(item.data)
        self._git("add", "S1.json", "S2.plist", "S3.json", "S4.json")
        self._git("commit", "-q", "-m", "S7")
        return self._git("rev-parse", "HEAD").decode().strip()


@pytest.fixture
def evidence_dag_tmp_git_repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    repo = TmpGitRepo(root)
    monkeypatch.setattr(gitmod, "_discover_repository_root_from_module_location", lambda: root)
    return repo


@pytest.fixture
def evidence_dag_frozen_artifacts():
    values = (("S1", "S1.json", b'{"s1":1}'), ("S2", "S2.plist", b"s2"),
              ("S3", "S3.json", b'{"s3":1}'), ("S4", "S4.json", b'{"s4":1}'))
    return tuple(FrozenArtifact(role, path, data, hashlib.sha256(data).hexdigest(), len(data))
                 for role, path, data in values)


@pytest.fixture
def evidence_dag_s7_anchor(evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts):
    return anchormod.create_s7_anchor(evidence_dag_tmp_git_repo.base, evidence_dag_frozen_artifacts)


def _authority(repo):
    blob = repo._git("rev-parse", f"{repo.base}:controller.json").decode().strip()
    return AuthorityTuple(repo.base, blob, blob, blob, 1)


@pytest.fixture
def evidence_dag_verified_repository_context(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor):
    return gitmod.verify_repository_context(_authority(evidence_dag_tmp_git_repo), evidence_dag_s7_anchor.commit_sha)


@pytest.fixture
def evidence_dag_anchored_s1(evidence_dag_verified_repository_context, evidence_dag_s7_anchor):
    return anchormod.resolve_anchored_s1(evidence_dag_verified_repository_context, evidence_dag_s7_anchor)


def anchor_mutation_fixture(mutation, repo, artifacts):
    anchor = anchormod.create_s7_anchor(repo.base, artifacts)
    if mutation == "wrong_parent":
        return anchormod.verify_s7_anchor(S7AnchorCreateResult(anchor.commit_sha, anchor.tree_sha, "0" * 40, anchor.anchored), artifacts)
    # Build a separately committed falsifier with one controlled tree mutation.
    repo.commit_artifacts(artifacts)
    if mutation == "missing":
        repo._git("rm", "S4.json")
    elif mutation == "extra":
        (repo.root / "extra.txt").write_bytes(b"extra")
        repo._git("add", "extra.txt")
    elif mutation == "changed":
        (repo.root / "S1.json").write_bytes(b"changed")
        repo._git("add", "S1.json")
    repo._git("commit", "-q", "-m", f"mutation-{mutation}")
    bad = repo._git("rev-parse", "HEAD").decode().strip()
    blobs = tuple(AnchoredBlob(x.repository_path, repo._git("rev-parse", f"{bad}:{x.repository_path}").decode().strip(),
                               x.sha256, x.octets) for x in artifacts if (repo.root / x.repository_path).exists())
    parent = repo._git("rev-parse", f"{bad}^").decode().strip()
    anchor = S7AnchorCreateResult(bad, repo._git("rev-parse", f"{bad}^{{tree}}").decode().strip(), parent, blobs)
    return anchormod.verify_s7_anchor(anchor, artifacts)


def test_s7_exact_set_parent_and_reread(evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts):
    anchor = anchormod.create_s7_anchor(evidence_dag_tmp_git_repo.base, evidence_dag_frozen_artifacts)
    assert len(anchor.anchored) == 4
    assert {x.repository_path for x in anchor.anchored} == {"S1.json", "S2.plist", "S3.json", "S4.json"}
    assert anchormod.verify_s7_anchor(anchor, evidence_dag_frozen_artifacts).passed


def test_verified_context_and_s7_share_exact_tmp_repo_lineage(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor,
                                                               evidence_dag_verified_repository_context,
                                                               evidence_dag_anchored_s1):
    assert evidence_dag_verified_repository_context.canonical_root == evidence_dag_tmp_git_repo.root
    assert evidence_dag_verified_repository_context.evaluation_commit == evidence_dag_s7_anchor.commit_sha
    assert anchormod._extract_registered_anchored_s1(evidence_dag_anchored_s1, evidence_dag_verified_repository_context) is evidence_dag_anchored_s1.frozen_s1


@pytest.mark.parametrize("mutation", ["missing", "extra", "changed", "wrong_parent"])
def test_anchor_mutations_fail(mutation, evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts):
    result = anchor_mutation_fixture(mutation, evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts)
    assert result.passed is False

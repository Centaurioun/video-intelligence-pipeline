"""Task 7 exact S7 anchor and registered S1 lineage regressions."""
from __future__ import annotations

import hashlib
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import (
    AnchoredBlob, AuthorityTuple, EvidenceDagError, FrozenArtifact, S7AnchorCreateResult,
)
from gate0.feasibility import macos_stage_b_evidence_git as gitmod
from gate0.feasibility import macos_stage_b_evidence_anchor as anchormod

_ORIGINAL_ROOT_DISCOVERY = gitmod._discover_repository_root_from_module_location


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

    def commit_intermediate(self):
        (self.root / "intermediate.txt").write_bytes(b"between S0 and S7")
        self._git("add", "intermediate.txt")
        self._git("commit", "-q", "-m", "intermediate")
        return self._git("rev-parse", "HEAD").decode().strip()

    def commit_support_anchor(self, artifacts, parent_commit=None):
        """Create the plan's test-support S7 with Git plumbing, independent of production code."""
        parent_commit = parent_commit or self.base
        rows = []
        anchored = []
        for item in artifacts:
            result = subprocess.run(("git", "hash-object", "-w", "--stdin"), cwd=self.root,
                                   env=self.env, input=item.data, check=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            blob = result.stdout.decode("ascii").strip()
            rows.append(f"100644 blob {blob}\t{item.repository_path}\n".encode("ascii"))
            anchored.append(AnchoredBlob(item.repository_path, blob, item.sha256, item.octets))
        tree = subprocess.run(("git", "mktree"), cwd=self.root, env=self.env, input=b"".join(sorted(rows, key=lambda row: row.split(b"\t", 1)[1])),
                              check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode("ascii").strip()
        commit = subprocess.run(("git", "commit-tree", tree, "-p", parent_commit, "-m", "test-support S7"),
                                cwd=self.root, env=self.env, check=True, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE).stdout.decode("ascii").strip()
        return S7AnchorCreateResult(commit, tree, parent_commit, tuple(anchored))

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
    return evidence_dag_tmp_git_repo.commit_support_anchor(evidence_dag_frozen_artifacts)


def _authority(repo):
    blob = repo._git("rev-parse", f"{repo.base}:controller.json").decode().strip()
    return AuthorityTuple(repo.base, blob, blob, blob, 1)


def test_git_input_retries_nonblocking_stdin_write(evidence_dag_tmp_git_repo, monkeypatch):
    payload = b"deterministic nonblocking stdin regression"
    expected = subprocess.run(("git", "hash-object", "--stdin"), cwd=evidence_dag_tmp_git_repo.root,
                              input=payload, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE).stdout
    real_write = os.write
    calls = 0

    def raise_blocking_once(fd, data):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise BlockingIOError(11, "injected nonblocking pipe backpressure")
        return real_write(fd, data)

    monkeypatch.setattr(anchormod.os, "write", raise_blocking_once)

    actual = anchormod._git_input(("hash-object", "--stdin"), evidence_dag_tmp_git_repo.root, payload)

    assert calls >= 2
    assert actual == expected


@pytest.fixture
def evidence_dag_verified_repository_context(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor):
    return gitmod.verify_repository_context(_authority(evidence_dag_tmp_git_repo), evidence_dag_s7_anchor.commit_sha)


@pytest.fixture
def evidence_dag_anchored_s1(evidence_dag_verified_repository_context, evidence_dag_s7_anchor):
    return anchormod.resolve_anchored_s1(evidence_dag_verified_repository_context, evidence_dag_s7_anchor)


def anchor_mutation_fixture(mutation, repo, artifacts):
    anchor = repo.commit_support_anchor(artifacts)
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


def test_s7_exact_set_parent_and_reread(evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts, monkeypatch):
    anchor = evidence_dag_tmp_git_repo.commit_support_anchor(evidence_dag_frozen_artifacts)
    assert len(anchor.anchored) == 4
    assert anchor.parent_commit_sha == evidence_dag_tmp_git_repo.base
    assert {x.repository_path for x in anchor.anchored} == {"S1.json", "S2.plist", "S3.json", "S4.json"}
    assert anchormod.verify_s7_anchor(anchor, evidence_dag_frozen_artifacts).passed
    real_popen = subprocess.Popen

    def fail_hash_object(args, *positional, **kwargs):
        if tuple(args)[:2] == ("git", "hash-object"):
            raise OSError("injected hash-object launch failure")
        return real_popen(args, *positional, **kwargs)

    monkeypatch.setattr(anchormod.subprocess, "Popen", fail_hash_object)
    try:
        anchormod.create_s7_anchor(evidence_dag_tmp_git_repo.base, evidence_dag_frozen_artifacts)
    except EvidenceDagError:
        pass
    else:
        raise AssertionError("hash-object launch failure escaped EvidenceDagError")

    monkeypatch.setattr(anchormod.subprocess, "Popen", real_popen)
    children = []

    def oversized_hash_object(args, *positional, **kwargs):
        if tuple(args)[:2] == ("git", "hash-object"):
            child = real_popen((sys.executable, "-c",
                                "import sys,time; sys.stdout.buffer.write(b'x'*1000001); sys.stdout.flush(); time.sleep(5)"),
                               *positional, **kwargs)
            children.append(child)
            return child
        return real_popen(args, *positional, **kwargs)

    monkeypatch.setattr(anchormod.subprocess, "Popen", oversized_hash_object)
    try:
        anchormod.create_s7_anchor(evidence_dag_tmp_git_repo.base, evidence_dag_frozen_artifacts)
    except EvidenceDagError:
        pass
    else:
        raise AssertionError("oversized Git output escaped EvidenceDagError")
    assert children and children[0].returncode is not None and children[0].returncode < 0



def test_anchored_s1_is_constructed_from_exact_s7_blob(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor,
                                                           evidence_dag_verified_repository_context,
                                                           evidence_dag_anchored_s1):
    exact = gitmod.read_blob_at(evidence_dag_s7_anchor.commit_sha, "S1.json")
    assert evidence_dag_anchored_s1.frozen_s1.data == exact
    assert evidence_dag_anchored_s1.frozen_s1.sha256 == hashlib.sha256(exact).hexdigest()
    assert evidence_dag_anchored_s1.s1_blob_id == gitmod.blob_id_at(evidence_dag_s7_anchor.commit_sha, "S1.json")
    assert anchormod._extract_registered_anchored_s1(evidence_dag_anchored_s1, evidence_dag_verified_repository_context) is evidence_dag_anchored_s1.frozen_s1


def test_equal_value_caller_s1_cannot_substitute_for_registered_anchor(evidence_dag_verified_repository_context,
                                                                        evidence_dag_anchored_s1):
    caller_copy = replace(evidence_dag_anchored_s1)
    assert caller_copy == evidence_dag_anchored_s1
    assert caller_copy is not evidence_dag_anchored_s1
    reconstructed = type(evidence_dag_anchored_s1)(*(getattr(evidence_dag_anchored_s1, f)
                                                    for f in evidence_dag_anchored_s1.__dataclass_fields__))
    for candidate in (caller_copy, reconstructed):
        try:
            anchormod._extract_registered_anchored_s1(candidate, evidence_dag_verified_repository_context)
        except EvidenceDagError:
            pass
        else:
            raise AssertionError("equal-value or reconstructed S1 handle substituted for registered anchor")


def test_verified_context_and_s7_share_exact_tmp_repo_lineage(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor,
                                                               evidence_dag_verified_repository_context,
                                                               evidence_dag_anchored_s1,
                                                               evidence_dag_frozen_artifacts):
    assert evidence_dag_verified_repository_context.canonical_root == evidence_dag_tmp_git_repo.root
    assert evidence_dag_verified_repository_context.evaluation_commit == evidence_dag_s7_anchor.commit_sha
    assert anchormod._extract_registered_anchored_s1(evidence_dag_anchored_s1, evidence_dag_verified_repository_context) is evidence_dag_anchored_s1.frozen_s1
    intermediate = evidence_dag_tmp_git_repo.commit_intermediate()
    non_s0_anchor = evidence_dag_tmp_git_repo.commit_support_anchor(
        evidence_dag_frozen_artifacts, parent_commit=intermediate)
    assert anchormod.verify_s7_anchor(non_s0_anchor, evidence_dag_frozen_artifacts).passed
    non_s0_context = gitmod.verify_repository_context(
        _authority(evidence_dag_tmp_git_repo), non_s0_anchor.commit_sha)
    assert non_s0_context.evaluation_commit == non_s0_anchor.commit_sha
    assert non_s0_anchor.parent_commit_sha == intermediate
    assert non_s0_anchor.parent_commit_sha != non_s0_context.base_controller_commit
    try:
        anchormod.resolve_anchored_s1(non_s0_context, non_s0_anchor)
    except EvidenceDagError:
        pass
    else:
        raise AssertionError("valid S7 with an intermediate parent differing from S0 was accepted")


@pytest.mark.parametrize("mutation", ["missing", "extra", "changed", "wrong_parent"])
def test_anchor_mutations_fail(mutation, evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts):
    result = anchor_mutation_fixture(mutation, evidence_dag_tmp_git_repo, evidence_dag_frozen_artifacts)
    assert result.passed is False


def test_tmp_repo_monkeypatch_is_test_only_nonretained(evidence_dag_tmp_git_repo, monkeypatch):
    assert gitmod._discover_repository_root_from_module_location is not _ORIGINAL_ROOT_DISCOVERY
    monkeypatch.undo()
    assert gitmod._discover_repository_root_from_module_location is _ORIGINAL_ROOT_DISCOVERY

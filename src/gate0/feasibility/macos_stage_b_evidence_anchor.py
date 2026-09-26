"""Exact S7 anchoring and opaque S1 lineage handles."""
from __future__ import annotations

import hashlib
import re
import subprocess
from dataclasses import replace

from gate0.feasibility.macos_stage_b_evidence_constants import (
    AnchoredBlob, AnchoredS1Handle, EvidenceDagError, EvidenceFailureCode,
    FrozenArtifact, S7AnchorCreateResult, S7VerificationResult,
    VerifiedRepositoryContext,
)
from gate0.feasibility import macos_stage_b_evidence_git as gitmod

_FAILURE = EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED
_PATHS = ("S1.json", "S2.plist", "S3.json", "S4.json")
_ROLES = ("S1", "S2", "S3", "S4")
_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HANDLE_REGISTRY: dict[int, tuple[AnchoredS1Handle, VerifiedRepositoryContext, FrozenArtifact]] = {}


def _fail(reason: str) -> EvidenceDagError:
    return EvidenceDagError(_FAILURE, reason)


def _validate_artifacts(artifacts: tuple[FrozenArtifact, ...]) -> None:
    if type(artifacts) is not tuple or len(artifacts) != 4:
        raise _fail("S7 artifact set must contain exactly four artifacts")
    for item, role, path in zip(artifacts, _ROLES, _PATHS):
        if (type(item) is not FrozenArtifact or item.role != role or item.repository_path != path
                or type(item.data) is not bytes or item.sha256 != hashlib.sha256(item.data).hexdigest()
                or type(item.octets) is not int or item.octets != len(item.data)):
            raise _fail("S7 artifact is malformed or out of canonical order")


def _git(argv: tuple[str, ...], cwd) -> bytes:
    try:
        result = subprocess.run(("git", *argv), cwd=cwd, env={
            "PATH": __import__("os").environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(__import__("pathlib").Path.home()),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": __import__("os").devnull,
            "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C",
        }, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=10, check=False, shell=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise _fail(f"Git anchor operation failed: {type(exc).__name__}") from exc
    if result.returncode or len(result.stdout) > 1_000_000:
        raise _fail("Git anchor operation failed or exceeded output bound")
    return result.stdout


def create_s7_anchor(parent_commit_sha: str, artifacts: tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact]) -> S7AnchorCreateResult:
    _validate_artifacts(artifacts)
    if not isinstance(parent_commit_sha, str) or not _HEX40.fullmatch(parent_commit_sha):
        raise _fail("invalid S7 parent commit")
    root = gitmod._root()
    if gitmod.object_type(parent_commit_sha) != "commit":
        raise _fail("S7 parent is not a commit")
    rows = []
    anchored = []
    for artifact in artifacts:
        # Pass bytes through stdin so artifact paths never name worktree files.
        proc = subprocess.run(("git", "hash-object", "-w", "--stdin"), cwd=root,
                              env={"PATH": __import__("os").environ.get("PATH", "/usr/bin:/bin"),
                                   "HOME": str(__import__("pathlib").Path.home()),
                                   "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": __import__("os").devnull,
                                   "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"},
                              input=artifact.data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=10, check=False, shell=False)
        if proc.returncode or not _HEX40.fullmatch(proc.stdout.decode("ascii", "strict").strip()):
            raise _fail("could not materialize S7 blob")
        oid = proc.stdout.decode("ascii").strip()
        rows.append(f"100644 blob {oid}\t{artifact.repository_path}\n".encode("ascii"))
        anchored.append(AnchoredBlob(artifact.repository_path, oid, artifact.sha256, artifact.octets))
    proc = subprocess.run(("git", "mktree"), cwd=root,
                          env={"PATH": __import__("os").environ.get("PATH", "/usr/bin:/bin"),
                               "HOME": str(__import__("pathlib").Path.home()), "GIT_CONFIG_NOSYSTEM": "1",
                               "GIT_CONFIG_GLOBAL": __import__("os").devnull, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"},
                          input=b"".join(sorted(rows)), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=10, check=False, shell=False)
    if proc.returncode:
        raise _fail("could not construct S7 tree")
    tree_sha = proc.stdout.decode("ascii").strip()
    commit = _git(("commit-tree", tree_sha, "-p", parent_commit_sha, "-m", "Gate-0 S7 evidence anchor"), root).decode("ascii").strip()
    anchor = S7AnchorCreateResult(commit, tree_sha, parent_commit_sha, tuple(anchored))
    if not verify_s7_anchor(anchor, artifacts).passed:
        raise _fail("new S7 anchor failed reread verification")
    return anchor


def verify_s7_anchor(anchor: S7AnchorCreateResult, artifacts: tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact]) -> S7VerificationResult:
    try:
        _validate_artifacts(artifacts)
        if type(anchor) is not S7AnchorCreateResult or type(anchor.anchored) is not tuple or len(anchor.anchored) != 4:
            raise _fail("malformed S7 anchor record")
        if tuple(x.repository_path for x in anchor.anchored if type(x) is AnchoredBlob) != _PATHS:
            raise _fail("S7 blob descriptors are not in canonical order")
        root = gitmod._root()
        gitmod._oid(anchor.commit_sha, "commit")
        gitmod._oid(anchor.parent_commit_sha, "commit")
        if gitmod.commit_parent(anchor.commit_sha) != anchor.parent_commit_sha:
            raise _fail("S7 parent differs from anchor declaration")
        tree = gitmod.commit_tree(anchor.commit_sha)
        if tree != anchor.tree_sha:
            raise _fail("S7 tree differs from anchor declaration")
        listing = gitmod._run_git(("ls-tree", "-rz", "--full-tree", anchor.commit_sha), root).stdout
        entries = []
        for record in listing.split(b"\0"):
            if not record:
                continue
            meta, name = record.split(b"\t", 1)
            mode, kind, oid = meta.split(b" ", 2)
            entries.append((name.decode("utf-8", "strict"), mode, kind, oid.decode("ascii")))
        if tuple(sorted(x[0] for x in entries)) != tuple(sorted(_PATHS)) or any(x[1:3] != (b"100644", b"blob") for x in entries):
            raise _fail("S7 tree is not the exact closed artifact set")
        by_path = {x[0]: x[3] for x in entries}
        recorded = {x.repository_path: x for x in anchor.anchored if type(x) is AnchoredBlob}
        if len(recorded) != 4 or set(recorded) != set(_PATHS):
            raise _fail("anchor blob descriptors are not exact")
        digests = []
        for artifact in artifacts:
            blob_id = by_path[artifact.repository_path]
            raw = gitmod.read_blob_at(anchor.commit_sha, artifact.repository_path)
            if raw != artifact.data or hashlib.sha256(raw).hexdigest() != artifact.sha256 or len(raw) != artifact.octets:
                raise _fail("S7 reread differs from frozen artifact")
            descriptor = recorded[artifact.repository_path]
            if (descriptor.blob_id != blob_id or descriptor.sha256 != artifact.sha256
                    or descriptor.octets != artifact.octets):
                raise _fail("S7 blob descriptor differs from committed object")
            digests.append((artifact.repository_path, artifact.sha256))
        return S7VerificationResult(True, None, tuple(digests))
    except (EvidenceDagError, ValueError, UnicodeError, IndexError):
        return S7VerificationResult(False, _FAILURE, ())


def resolve_anchored_s1(repository_context: VerifiedRepositoryContext, anchor: S7AnchorCreateResult) -> AnchoredS1Handle:
    gitmod._validate_verified_repository_context(repository_context)
    if type(anchor) is not S7AnchorCreateResult:
        raise _fail("S7 anchor has invalid type")
    artifacts_list = []
    for role, path in zip(_ROLES, _PATHS):
        raw = gitmod.read_blob_at(anchor.commit_sha, path)
        artifacts_list.append(FrozenArtifact(role, path, raw, hashlib.sha256(raw).hexdigest(), len(raw)))
    artifacts = tuple(artifacts_list)
    if not verify_s7_anchor(anchor, artifacts).passed:
        raise _fail("S7 anchor verification failed")
    if anchor.commit_sha != repository_context.evaluation_commit:
        raise _fail("S7 anchor and verified repository context differ")
    if anchor.parent_commit_sha != repository_context.base_controller_commit:
        raise _fail("S7 parent differs from verified controller base")
    s1 = artifacts[0]
    handle = AnchoredS1Handle(anchor.commit_sha, "S1.json", anchor.anchored[0].blob_id, s1,
                              repository_context.generation_identity, repository_context._registration_token, object())
    _HANDLE_REGISTRY[id(handle)] = (handle, repository_context, s1)
    return handle


def _extract_registered_anchored_s1(handle: AnchoredS1Handle, repository_context: VerifiedRepositoryContext) -> FrozenArtifact:
    gitmod._validate_verified_repository_context(repository_context)
    record = _HANDLE_REGISTRY.get(id(handle))
    if type(handle) is not AnchoredS1Handle or record is None or record[0] is not handle or record[1] is not repository_context:
        raise _fail("S1 handle is not the exact registered handle for this context")
    if handle.frozen_s1 is not record[2] or handle.repository_context_token is not repository_context._registration_token:
        raise _fail("S1 handle lineage is invalid")
    return record[2]

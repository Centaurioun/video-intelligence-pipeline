"""Low-assurance, code-pinned admission of repository timing fixtures.

This component is a developer misconfiguration guard, not protection against an
actor who can replace the reviewed checkout, runner, or Git object database. The
allowlist below was selected from the immutable source commit/tree by the
controller. It admits timing recipe JSON only; it never authorizes video work.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import stat
from types import MappingProxyType
from typing import Mapping

from .bounded_admission import (
    AdmissionError,
    AdmissionLimits,
    AdmittedFileBytes,
    admit_relative_file_bytes,
    open_trusted_root,
)


SOURCE_REPOSITORY = "Centaurioun/video-intelligence-pipeline"
SOURCE_COMMIT = "215ec88270a2437a746fbab1f4842b83ee11c512"
SOURCE_TREE = "6a07cdfcc8807db4ed2142f4a9874241b3c85007"
FIXTURE_ROOT_RELATIVE = "tests/vip_fvs/fixtures"
_LIMITS = AdmissionLimits(max_bytes=4096, chunk_bytes=1024)
_ALLOWED_OPERATION = "read_timing_recipe"
_ALLOWED_PURPOSE = "synthetic_test"


class FixtureManifestError(ValueError):
    """A closed, fail-closed refusal from the pinned fixture component."""


@dataclass(frozen=True)
class FixturePolicyEntry:
    fixture_id: str
    relative_path: str
    blob_oid: str
    sha256: str
    byte_count: int
    artifact_kind: str
    allowed_operations: frozenset[str]
    allowed_purposes: frozenset[str]


@dataclass(frozen=True)
class PinnedPolicyFixtureReference:
    commit: str
    tree: str
    path: str
    blob_oid: str
    evidence: str = "MATCHED"


@dataclass(frozen=True)
class AdmittedTimingRecipe:
    fixture_id: str
    relative_path: str
    artifact_kind: str
    policy_fixture_ref: PinnedPolicyFixtureReference
    data: bytes
    sha256: str
    byte_count: int
    device: int
    inode: int
    source_occurrence_id: str | None = None
    source_occurrence_status: str = "NOT_OBSERVED"
    file_identity_evidence: str = "MEASURED"
    byte_evidence: str = "MEASURED"

    @property
    def file_identity(self) -> tuple[int, int]:
        return self.device, self.inode

    @property
    def policy_evidence(self) -> str:
        return self.policy_fixture_ref.evidence

    @property
    def blob_oid(self) -> str:
        return self.policy_fixture_ref.blob_oid


_fixture_rows = {
    "cfr_4s_shape": FixturePolicyEntry(
        fixture_id="cfr_4s_shape",
        relative_path="cfr_4s_shape.json",
        blob_oid="ed7780041be153138273848359c8e368493d3057",
        sha256="b1fdef7c7232e1e96f2bc3faff062ffdaa5755af5492c0b351f745cb32e1b975",
        byte_count=1834,
        artifact_kind="timing_recipe_json",
        allowed_operations=frozenset({_ALLOWED_OPERATION}),
        allowed_purposes=frozenset({_ALLOWED_PURPOSE}),
    ),
    "vfr_nonuniform": FixturePolicyEntry(
        fixture_id="vfr_nonuniform",
        relative_path="vfr_nonuniform.json",
        blob_oid="bbb8374548bb2021f9fd62c9c8e2cc6cfeb6c68b",
        sha256="0c966865b3b881319658a30a6dfb062dc00b467fc71cc2a0f41499969d72261e",
        byte_count=1294,
        artifact_kind="timing_recipe_json",
        allowed_operations=frozenset({_ALLOWED_OPERATION}),
        allowed_purposes=frozenset({_ALLOWED_PURPOSE}),
    ),
}
FIXTURES: Mapping[str, FixturePolicyEntry] = MappingProxyType(_fixture_rows)


def _repository_root() -> Path:
    """Return the package checkout root; callers cannot supply a root path."""
    return Path(__file__).absolute().parents[2]


def _repository_fixture_root() -> Path:
    return _repository_root() / FIXTURE_ROOT_RELATIVE


def _refuse(code: str, *, cause: BaseException | None = None) -> FixtureManifestError:
    error = FixtureManifestError(code)
    if cause is not None:
        error.__cause__ = cause
    return error


def admit_fixture(
    fixture_id: str,
    *,
    operation: str,
    purpose: str,
    occurrence_id: str | None = None,
) -> AdmittedTimingRecipe:
    """Authorize a known fixture ID, then measure its pinned bytes safely.

    The allowlist fixes the policy fixture reference and repository-relative path.
    User grants, roots, locators, policy digests, and arbitrary source paths are
    not accepted. A caller-supplied occurrence ID is refused because this
    admission cannot establish a unique physical source occurrence. Authorization
    and scope checks happen before opening the source file.
    """
    if not isinstance(fixture_id, str) or fixture_id not in FIXTURES:
        raise _refuse("FIXTURE_ID_UNKNOWN")
    entry = FIXTURES[fixture_id]
    if (not isinstance(operation, str)
            or not isinstance(purpose, str)
            or operation not in entry.allowed_operations
            or purpose not in entry.allowed_purposes
            or entry.artifact_kind != "timing_recipe_json"):
        raise _refuse("FIXTURE_SCOPE_REFUSED")
    if occurrence_id is not None:
        raise _refuse("FIXTURE_OCCURRENCE_NOT_OBSERVED")

    try:
        with open_trusted_root(_repository_fixture_root()) as root:
            measured: AdmittedFileBytes = admit_relative_file_bytes(
                root,
                entry.relative_path,
                limits=_LIMITS,
                expected_sha256=entry.sha256,
            )
    except AdmissionError as exc:
        if exc.reason == "DIGEST_MISMATCH":
            raise _refuse("FIXTURE_BYTES_MISMATCH", cause=exc) from exc
        raise _refuse(f"FIXTURE_SOURCE_REFUSED:{exc.reason}", cause=exc) from exc

    if measured.byte_count != entry.byte_count:
        raise _refuse("FIXTURE_BYTES_MISMATCH")
    if measured.sha256 != entry.sha256:
        raise _refuse("FIXTURE_BYTES_MISMATCH")
    try:
        current = os.stat(
            _repository_fixture_root() / entry.relative_path,
            follow_symlinks=False,
        )
    except OSError as exc:
        raise _refuse("FIXTURE_SOURCE_REFUSED:FILE_UNAVAILABLE", cause=exc) from exc
    if (not stat.S_ISREG(current.st_mode)
            or (current.st_dev, current.st_ino) != measured.file_identity):
        raise _refuse("FIXTURE_SOURCE_REFUSED:PATH_IDENTITY_CHANGED")
    if current.st_nlink != 1:
        raise _refuse("FIXTURE_OCCURRENCE_LINKED")
    return AdmittedTimingRecipe(
        fixture_id=entry.fixture_id,
        relative_path=entry.relative_path,
        artifact_kind=entry.artifact_kind,
        policy_fixture_ref=PinnedPolicyFixtureReference(
            commit=SOURCE_COMMIT,
            tree=SOURCE_TREE,
            path=f"{FIXTURE_ROOT_RELATIVE}/{entry.relative_path}",
            blob_oid=entry.blob_oid,
        ),
        data=measured.data,
        sha256=measured.sha256,
        byte_count=measured.byte_count,
        device=measured.device,
        inode=measured.inode,
    )

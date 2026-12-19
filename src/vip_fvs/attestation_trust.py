"""Pinned local attestation policy; reviewer authenticity is not asserted."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import Mapping

from persistent_local_index.model_space import canonical_json

_MAX_CONFIG_BYTES = 256 * 1024
_MAX_APPROVALS = 2048
_HEX_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_WORKSPACE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")


@dataclass(frozen=True)
class AttestationTrustEvidence:
    attestation_sha256: str
    reviewer_identity: str
    generation_id: str
    space_id: str


@dataclass(frozen=True)
class ApprovedAttestation:
    attestation_sha256: str
    reviewer_identity: str
    generation_id: str
    space_id: str


@dataclass(frozen=True)
class TrustedLocalConfig:
    path: Path
    workspace_root: Path
    workspace_id: str
    policy_sha256: str
    approved_attestations: Mapping[str, ApprovedAttestation]

    def trusts(self, evidence: AttestationTrustEvidence) -> bool:
        approval = self.approved_attestations.get(evidence.attestation_sha256)
        return bool(approval is not None and approval == ApprovedAttestation(
            evidence.attestation_sha256, evidence.reviewer_identity,
            evidence.generation_id, evidence.space_id))


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("TRUST_CONFIG_DUPLICATE_JSON_KEY")
        out[key] = value
    return out


def _identity(value: object, code: str) -> str:
    if (type(value) is not str or not value or len(value) > 256
            or any(ord(char) < 32 or ord(char) == 127 for char in value)):
        raise ValueError(code)
    return value


def load_trusted_local_config(path: str | Path) -> TrustedLocalConfig:
    """Load only an owner-controlled regular file; never discover trust locally."""
    config_path = Path(os.path.abspath(path))
    workspace_root = config_path.parent.resolve(strict=True)
    if config_path.parent != workspace_root or config_path.is_symlink():
        raise ValueError("TRUST_CONFIG_PATH_SYMLINK_REFUSED")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(config_path, flags)
    except OSError as exc:
        raise ValueError("TRUST_CONFIG_UNAVAILABLE") from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o022 or info.st_size > _MAX_CONFIG_BYTES):
            raise ValueError("TRUST_CONFIG_FILE_NOT_TRUSTED")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(_MAX_CONFIG_BYTES + 1)
    finally:
        os.close(fd)
    if len(raw) > _MAX_CONFIG_BYTES:
        raise ValueError("TRUST_CONFIG_TOO_LARGE")
    try:
        document = json.loads(raw, object_pairs_hook=_no_duplicate_keys,
                              parse_constant=lambda _value: (_ for _ in ()).throw(
                                  ValueError("TRUST_CONFIG_NONFINITE_NUMBER")))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("TRUST_CONFIG_INVALID_JSON") from exc
    if (type(document) is not dict
            or set(document) != {"schema_version", "scope", "workspace_id", "approved_attestations"}
            or document["schema_version"] != 1
            or document["scope"] != "SYNTHETIC_ONLY"):
        raise ValueError("TRUST_CONFIG_SCHEMA_INVALID")
    workspace_id = document["workspace_id"]
    if type(workspace_id) is not str or _WORKSPACE_ID.fullmatch(workspace_id) is None:
        raise ValueError("TRUST_CONFIG_WORKSPACE_ID_INVALID")
    approvals = document["approved_attestations"]
    if type(approvals) is not list or len(approvals) > _MAX_APPROVALS:
        raise ValueError("TRUST_CONFIG_APPROVALS_INVALID")
    entries: dict[str, ApprovedAttestation] = {}
    expected = {"attestation_sha256", "reviewer_identity", "generation_id", "space_id"}
    for item in approvals:
        if type(item) is not dict or set(item) != expected:
            raise ValueError("TRUST_CONFIG_APPROVAL_SHAPE_INVALID")
        digest = item["attestation_sha256"]
        if type(digest) is not str or _HEX_SHA256.fullmatch(digest) is None or digest in entries:
            raise ValueError("TRUST_CONFIG_APPROVAL_DIGEST_INVALID_OR_DUPLICATE")
        entries[digest] = ApprovedAttestation(
            digest, _identity(item["reviewer_identity"], "TRUST_CONFIG_REVIEWER_INVALID"),
            _identity(item["generation_id"], "TRUST_CONFIG_GENERATION_INVALID"),
            _identity(item["space_id"], "TRUST_CONFIG_SPACE_INVALID"))
    return TrustedLocalConfig(config_path, workspace_root, workspace_id,
                              hashlib.sha256(raw).hexdigest(), MappingProxyType(entries))

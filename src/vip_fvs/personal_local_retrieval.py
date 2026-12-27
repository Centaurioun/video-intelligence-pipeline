"""Explicit personal-local capability for reading an already admitted index.

This is an application-level capability, not an OS security boundary. Its
anchors are supplied by the selected local runtime configuration.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any

_SEAL = object()
_TRUST_SEAL = object()
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
PERSONAL_CONFIG_SCHEMA_ID = "vip07.personal-local-retrieval-config.v1"


@dataclass(frozen=True)
class PersonalLocalRetrievalAuthority:
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    runtime_identity: str
    admission_receipt_sha256: str
    mode: str = "PERSONAL_LOCAL"
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _SEAL:
            raise TypeError("PERSONAL_LOCAL_RETRIEVAL_AUTHORITY_SEALED")


@dataclass(frozen=True)
class PersonalLocalAdmissionTrustExpectation:
    video_generation_id: str
    video_revision_id: str
    admission_receipt_sha256: str
    artifact_commitments: dict[str, str]
    model_identity: str
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _TRUST_SEAL:
            raise TypeError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_SEALED")
        object.__setattr__(self, "artifact_commitments", MappingProxyType(dict(self.artifact_commitments)))


class AuthenticatedPersonalLocalVideoSnapshot:
    __slots__ = ("snapshot", "admission_receipt_sha256", "_seal")
    _SNAPSHOT_SEAL = object()

    def __init__(self, snapshot: object, admission_receipt_sha256: str, *, _seal: object = None):
        if _seal is not self._SNAPSHOT_SEAL:
            raise TypeError("PERSONAL_LOCAL_AUTHENTICATED_SNAPSHOT_READER_ISSUED")
        object.__setattr__(self, "snapshot", snapshot)
        object.__setattr__(self, "admission_receipt_sha256", admission_receipt_sha256)
        object.__setattr__(self, "_seal", _seal)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("PERSONAL_LOCAL_AUTHENTICATED_SNAPSHOT_IMMUTABLE")

    def close(self) -> None:
        close_fn = getattr(self.snapshot, "close", None)
        if callable(close_fn):
            close_fn()

    def __enter__(self) -> "AuthenticatedPersonalLocalVideoSnapshot":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


@dataclass(frozen=True)
class PersonalLocalRetrievalResult:
    query_sha256: str
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    hits: tuple[Any, ...]
    runtime_mode: str = "PERSONAL_LOCAL"


@dataclass(frozen=True)
class PersonalLocalRetrievalConfig:
    config_path: Path
    config_sha256: str
    index_root: Path
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    runtime_identity: str
    admission_receipt_sha256: str
    artifact_commitments: Any
    model_root: Path
    model_revision: str
    weights_sha256: str
    processor_digest: str
    model_inventory_sha256: str
    representation_version: str
    direct_modality_identity_path: Path | None = None
    expected_direct_modality_identity_sha256: str | None = None
    precall_binding_path: Path | None = None
    expected_precall_binding_sha256: str | None = None
    max_query_chars: int = 512


def load_personal_local_retrieval_config(
    config_path: str | os.PathLike[str], expected_sha256: str | None = None,
) -> PersonalLocalRetrievalConfig:
    """Load a closed, digest-pinned PERSONAL_LOCAL config without pilot fields."""
    path = Path(config_path)
    if not path.is_absolute():
        raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and (type(expected_sha256) is not str or digest != expected_sha256):
        raise ValueError("PERSONAL_LOCAL_CONFIG_SHA256_MISMATCH")
    try:
        def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
            result: dict[str, object] = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("PERSONAL_LOCAL_CONFIG_DUPLICATE_FIELD")
                result[key] = value
            return result
        doc = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID") from exc
    required = {
        "schema_id", "index_root", "generation_id", "revision_id", "video_space_id",
        "profile_fingerprint", "runtime_identity", "admission_receipt_sha256",
        "artifact_commitments", "model_root", "model_revision", "weights_sha256",
        "processor_digest", "model_inventory_sha256", "representation_version",
    }
    optional = {
        "direct_modality_identity_path", "expected_direct_modality_identity_sha256",
        "precall_binding_path", "expected_precall_binding_sha256", "max_query_chars",
    }
    if type(doc) is not dict or set(doc) - required - optional or required - set(doc):
        raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
    if doc["schema_id"] != PERSONAL_CONFIG_SCHEMA_ID:
        raise ValueError("PERSONAL_LOCAL_CONFIG_SCHEMA_INVALID")
    if doc["representation_version"] != "direct-modality-v2":
        raise ValueError("PERSONAL_LOCAL_CONFIG_REPRESENTATION_INVALID")
    for key in ("generation_id", "revision_id", "video_space_id", "runtime_identity", "model_revision"):
        if type(doc[key]) is not str or not doc[key]:
            raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
    for key in ("profile_fingerprint", "admission_receipt_sha256", "weights_sha256", "processor_digest", "model_inventory_sha256"):
        if type(doc[key]) is not str or not _DIGEST.fullmatch(doc[key]):
            raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
    expected_commitment_keys = {"manifest", "database", "vectors", "seal"}
    commitments = doc["artifact_commitments"]
    if (type(commitments) is not dict or set(commitments) != expected_commitment_keys
            or any(type(v) is not str or not _DIGEST.fullmatch(v) for v in commitments.values())):
        raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")

    def abs_path(key: str, required_path: bool = True) -> Path | None:
        value = doc.get(key)
        if value is None and not required_path:
            return None
        if type(value) is not str or not Path(value).is_absolute() or ".." in Path(value).parts:
            raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
        return Path(value)

    def paired_path(path_key: str, digest_key: str) -> tuple[Path | None, str | None]:
        p, h = doc.get(path_key), doc.get(digest_key)
        if p is None and h is None:
            return None, None
        if type(p) is not str or not Path(p).is_absolute() or ".." in Path(p).parts:
            raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
        if type(h) is not str or not _DIGEST.fullmatch(h):
            raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
        return Path(p), h

    direct_path, direct_digest = paired_path("direct_modality_identity_path", "expected_direct_modality_identity_sha256")
    binding_path, binding_digest = paired_path("precall_binding_path", "expected_precall_binding_sha256")
    max_chars = doc.get("max_query_chars", 512)
    if type(max_chars) is not int or not 1 <= max_chars <= 4096:
        raise ValueError("PERSONAL_LOCAL_CONFIG_INVALID")
    return PersonalLocalRetrievalConfig(
        path, digest, abs_path("index_root"), doc["generation_id"], doc["revision_id"],
        doc["video_space_id"], doc["profile_fingerprint"], doc["runtime_identity"],
        doc["admission_receipt_sha256"], MappingProxyType(dict(commitments)),
        abs_path("model_root"), doc["model_revision"], doc["weights_sha256"],
        doc["processor_digest"], doc["model_inventory_sha256"], doc["representation_version"],
        direct_path, direct_digest, binding_path, binding_digest, max_chars,
    )


def issue_personal_local_admission_trust_expectation(
    *, generation_id: str, revision_id: str, admission_receipt_sha256: str,
    manifest_sha256: str, database_sha256: str, vectors_sha256: str,
    seal_sha256: str, model_identity: str,
) -> PersonalLocalAdmissionTrustExpectation:
    commitments = {
        "manifest": manifest_sha256, "database": database_sha256,
        "vectors": vectors_sha256, "seal": seal_sha256,
    }
    if (not generation_id or not revision_id or not model_identity
            or not _DIGEST.fullmatch(admission_receipt_sha256)
            or any(type(value) is not str or not _DIGEST.fullmatch(value) for value in commitments.values())):
        raise ValueError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_INVALID")
    return PersonalLocalAdmissionTrustExpectation(
        generation_id, revision_id, admission_receipt_sha256,
        commitments, model_identity, _seal=_TRUST_SEAL,
    )


def issue_personal_local_retrieval_authority(
    *, generation_id: str, revision_id: str, video_space_id: str,
    profile_fingerprint: str, runtime_identity: str, admission_receipt_sha256: str,
) -> PersonalLocalRetrievalAuthority:
    if (type(generation_id) is not str or not generation_id
            or type(revision_id) is not str or not revision_id
            or type(video_space_id) is not str or not video_space_id
            or type(runtime_identity) is not str or not runtime_identity
            or type(profile_fingerprint) is not str or not _DIGEST.fullmatch(profile_fingerprint)
            or type(admission_receipt_sha256) is not str or not _DIGEST.fullmatch(admission_receipt_sha256)):
        raise ValueError("PERSONAL_LOCAL_RETRIEVAL_AUTHORITY_INVALID")
    return PersonalLocalRetrievalAuthority(
        generation_id, revision_id, video_space_id, profile_fingerprint,
        runtime_identity, admission_receipt_sha256, _seal=_SEAL,
    )


__all__ = [
    "PersonalLocalAdmissionTrustExpectation", "PersonalLocalRetrievalAuthority",
    "issue_personal_local_admission_trust_expectation", "issue_personal_local_retrieval_authority",
]

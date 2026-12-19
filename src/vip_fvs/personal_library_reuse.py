"""Artifact-specific compatibility keys and integrity-checked reuse decisions.

This module plans and verifies reuse only. It does not decode media, run models,
move artifacts, mutate indexes, or publish generations.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Any, Mapping

from .personal_library_registry import SourceRevisionId
from .personal_local_library_snapshot import VideoWindowCompatibility

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PLAN_SCHEMA = "vip.personal-library.artifact-plan.v1"
_DEPENDENCIES = {
    "source_probe": frozenset({"source_revision_id", "source_sha256", "probe_profile_sha256"}),
    "temporal_samples": frozenset({"source_revision_id", "source_sha256", "temporal_profile_sha256"}),
    "preview": frozenset({"source_revision_id", "source_sha256", "temporal_sampling_key", "preview_profile_sha256"}),
    "embedding": frozenset({"source_revision_id", "source_sha256", "temporal_sampling_key", "embedding_profile_sha256"}),
    "search_index": frozenset({"embedding_keys", "index_schema_id", "occurrence_projection_sha256"}),
}


class ArtifactKind(str, Enum):
    SOURCE_PROBE = "source_probe"
    TEMPORAL_SAMPLES = "temporal_samples"
    PREVIEW = "preview"
    EMBEDDING = "embedding"
    SEARCH_INDEX = "search_index"


class ReuseStatus(str, Enum):
    REUSE = "REUSE"
    REBUILD = "REBUILD"
    MISSING = "MISSING"
    CORRUPT = "CORRUPT"
    INCOMPATIBLE = "INCOMPATIBLE"


def _json_value(value: Any) -> Any:
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("ARTIFACT_PROFILE_VALUE_INVALID")
        return value
    if type(value) in (list, tuple):
        return [_json_value(item) for item in value]
    if type(value) is dict:
        if any(type(key) is not str or not key for key in value):
            raise ValueError("ARTIFACT_PROFILE_KEY_INVALID")
        return {key: _json_value(value[key]) for key in sorted(value)}
    raise ValueError("ARTIFACT_PROFILE_VALUE_INVALID")


def _canonical(value: Any) -> bytes:
    return json.dumps(_json_value(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def profile_fingerprint(profile: Mapping[str, Any]) -> str:
    if type(profile) is not dict or not profile:
        raise ValueError("ARTIFACT_PROFILE_INVALID")
    return hashlib.sha256(_canonical(profile)).hexdigest()


def _digest(value: object, name: str) -> str:
    if type(value) is not str or not _SHA256.fullmatch(value):
        raise ValueError(f"{name}_INVALID")
    return value


def _dependencies(kind: ArtifactKind, supplied: Mapping[str, Any]) -> tuple[tuple[str, Any], ...]:
    if not isinstance(kind, ArtifactKind) or type(supplied) is not dict:
        raise ValueError("ARTIFACT_DEPENDENCIES_INVALID")
    expected = _DEPENDENCIES[kind.value]
    if set(supplied) != expected:
        raise ValueError("ARTIFACT_DEPENDENCIES_INVALID")
    normalized = dict(supplied)
    if kind is ArtifactKind.SOURCE_PROBE:
        SourceRevisionId(normalized["source_revision_id"])
        _digest(normalized["source_sha256"], "SOURCE_SHA256")
        _digest(normalized["probe_profile_sha256"], "PROBE_PROFILE_SHA256")
    elif kind is ArtifactKind.TEMPORAL_SAMPLES:
        SourceRevisionId(normalized["source_revision_id"])
        _digest(normalized["source_sha256"], "SOURCE_SHA256")
        _digest(normalized["temporal_profile_sha256"], "TEMPORAL_PROFILE_SHA256")
    elif kind is ArtifactKind.PREVIEW:
        SourceRevisionId(normalized["source_revision_id"])
        _digest(normalized["source_sha256"], "SOURCE_SHA256")
        _digest(normalized["temporal_sampling_key"], "TEMPORAL_SAMPLING_KEY")
        _digest(normalized["preview_profile_sha256"], "PREVIEW_PROFILE_SHA256")
    elif kind is ArtifactKind.EMBEDDING:
        SourceRevisionId(normalized["source_revision_id"])
        _digest(normalized["source_sha256"], "SOURCE_SHA256")
        _digest(normalized["temporal_sampling_key"], "TEMPORAL_SAMPLING_KEY")
        _digest(normalized["embedding_profile_sha256"], "EMBEDDING_PROFILE_SHA256")
    else:
        keys = normalized["embedding_keys"]
        if type(keys) not in (tuple, list) or not keys:
            raise ValueError("ARTIFACT_EMBEDDING_KEYS_INVALID")
        for key in keys:
            _digest(key, "EMBEDDING_KEY")
        normalized["embedding_keys"] = tuple(sorted(set(keys)))
        if len(normalized["embedding_keys"]) != len(keys):
            raise ValueError("ARTIFACT_EMBEDDING_KEYS_INVALID")
        if type(normalized["index_schema_id"]) is not str or not normalized["index_schema_id"]:
            raise ValueError("ARTIFACT_INDEX_SCHEMA_INVALID")
        _digest(normalized["occurrence_projection_sha256"], "OCCURRENCE_PROJECTION_SHA256")
    return tuple((key, _json_value(normalized[key])) for key in sorted(normalized))


@dataclass(frozen=True)
class ArtifactPlan:
    kind: ArtifactKind
    dependencies: tuple[tuple[str, Any], ...]
    compatibility_key: str


def build_artifact_plan(kind: ArtifactKind, dependencies: Mapping[str, Any]) -> ArtifactPlan:
    normalized = _dependencies(kind, dependencies)
    raw = _canonical({"schema": _PLAN_SCHEMA, "kind": kind.value,
                      "dependencies": dict(normalized)})
    return ArtifactPlan(kind, normalized, hashlib.sha256(raw).hexdigest())


def build_video_window_profiles(compatibility: VideoWindowCompatibility) -> tuple[str, str]:
    """Project existing closed retrieval compatibility into temporal/model profiles."""
    if type(compatibility) is not VideoWindowCompatibility:
        raise TypeError("VIDEO_WINDOW_COMPATIBILITY_REQUIRED")
    value = compatibility.to_dict()
    temporal = {name: value[name] for name in (
        "window_construction", "sampling_policy", "preprocessing", "stream_selection", "source_time_policy")}
    embedding = {name: value[name] for name in (
        "runtime_identity", "profile_fingerprint", "model_identity", "processor_identity",
        "encoder_contract", "d01_fingerprint", "dimension", "dtype", "normalization_tolerance")}
    return profile_fingerprint(temporal), profile_fingerprint(embedding)


@dataclass(frozen=True)
class ArtifactReference:
    kind: ArtifactKind
    compatibility_key: str
    path: Path
    sha256: str
    byte_count: int

    @classmethod
    def for_plan(cls, plan: ArtifactPlan, path: str | Path,
                 *, sha256: str = "0" * 64, byte_count: int = 1) -> "ArtifactReference":
        """Create a parsed reference record; integrity is checked before reuse."""
        if (type(plan) is not ArtifactPlan or not isinstance(plan.kind, ArtifactKind)
                or type(byte_count) is not int or byte_count <= 0):
            raise ValueError("ARTIFACT_REFERENCE_INVALID")
        _digest(sha256, "ARTIFACT_SHA256")
        artifact_path = Path(path)
        if not artifact_path.is_absolute():
            raise ValueError("ARTIFACT_PATH_MUST_BE_ABSOLUTE")
        return cls(plan.kind, plan.compatibility_key, artifact_path, sha256, byte_count)

    @classmethod
    def create(cls, plan: ArtifactPlan, path: str | Path, *, max_bytes: int = 1_000_000_000) -> "ArtifactReference":
        artifact_path = Path(path)
        digest, size = _read_artifact(artifact_path, max_bytes=max_bytes)
        return cls.for_plan(plan, artifact_path, sha256=digest, byte_count=size)


@dataclass(frozen=True)
class ReuseDecision:
    status: ReuseStatus
    reason_code: str
    compatibility_key: str


def _read_artifact(path: Path, *, max_bytes: int) -> tuple[str, int]:
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("ARTIFACT_READ_BOUND_INVALID")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise ValueError("ARTIFACT_UNSAFE_OR_UNAVAILABLE") from exc
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size <= 0 or before.st_size > max_bytes:
            raise ValueError("ARTIFACT_SIZE_OR_TYPE_INVALID")
        digest = hashlib.sha256()
        size = 0
        while True:
            block = os.read(fd, min(1024 * 1024, max_bytes + 1 - size))
            if not block:
                break
            size += len(block)
            if size > max_bytes:
                raise ValueError("ARTIFACT_SIZE_LIMIT_EXCEEDED")
            digest.update(block)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                or size != after.st_size):
            raise ValueError("ARTIFACT_CHANGED_DURING_READ")
        return digest.hexdigest(), size
    finally:
        os.close(fd)


def evaluate_reuse(plan: ArtifactPlan, reference: ArtifactReference | None,
                   *, max_bytes: int = 1_000_000_000) -> ReuseDecision:
    if type(plan) is not ArtifactPlan:
        raise TypeError("ARTIFACT_PLAN_REQUIRED")
    if reference is None:
        return ReuseDecision(ReuseStatus.MISSING, "ARTIFACT_REFERENCE_MISSING", plan.compatibility_key)
    if type(reference) is not ArtifactReference:
        return ReuseDecision(ReuseStatus.CORRUPT, "ARTIFACT_REFERENCE_INVALID", plan.compatibility_key)
    if reference.kind is not plan.kind or reference.compatibility_key != plan.compatibility_key:
        return ReuseDecision(ReuseStatus.INCOMPATIBLE, "ARTIFACT_DEPENDENCIES_CHANGED", plan.compatibility_key)
    try:
        actual_sha, actual_size = _read_artifact(reference.path, max_bytes=max_bytes)
    except FileNotFoundError:
        return ReuseDecision(ReuseStatus.MISSING, "ARTIFACT_FILE_MISSING", plan.compatibility_key)
    except (OSError, ValueError):
        return ReuseDecision(ReuseStatus.CORRUPT, "ARTIFACT_INTEGRITY_UNVERIFIED", plan.compatibility_key)
    if actual_sha != reference.sha256 or actual_size != reference.byte_count:
        return ReuseDecision(ReuseStatus.CORRUPT, "ARTIFACT_DIGEST_OR_SIZE_MISMATCH", plan.compatibility_key)
    return ReuseDecision(ReuseStatus.REUSE, "ARTIFACT_COMPATIBLE_AND_VERIFIED", plan.compatibility_key)

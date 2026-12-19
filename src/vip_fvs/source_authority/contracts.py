"""Canonical, exact-scoped grant envelopes for the local source authority."""
from __future__ import annotations

from dataclasses import dataclass
import base64
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

ALGORITHM = "ECDSA_P256_SHA256"
SIGNING_DOMAIN_PREFIX = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00"
_SCHEMA = "vip_fvs.source_authority.grant.v1"
_DOMAIN = "vip-source-authority/grant/v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


class GrantContractError(ValueError):
    """Malformed, unsupported, or noncanonical grant data."""


def _text(value: str, label: str) -> None:
    if not isinstance(value, str):
        raise GrantContractError(f"{label} must be non-empty text")
    if not value or "\x00" in value:
        raise GrantContractError(f"{label} must be non-empty text")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise GrantContractError(f"{label} is not valid UTF-8 text") from exc


def _timestamp(value: str, label: str) -> None:
    if not isinstance(value, str) or not _TIME.fullmatch(value):
        raise GrantContractError(f"{label} must be canonical UTC seconds")
    from datetime import datetime
    try:
        if datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            raise ValueError(value)
    except ValueError as exc:
        raise GrantContractError(f"{label} is invalid") from exc


def _unique_tuple(values: tuple[str, ...], label: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise GrantContractError(f"{label} must be a non-empty tuple")
    for value in values:
        _text(value, label)
    if len(set(values)) != len(values):
        raise GrantContractError(f"{label} values must be unique")


def _valid_relative_locator(value: str) -> bool:
    parts = value.split("/")
    return not value.startswith("/") and "\\" not in value and "://" not in value and all(part not in ("", ".", "..") for part in parts)


@dataclass(frozen=True)
class DiscoverMember:
    occurrence_id: str
    root: str
    relative_locator: str
    custody_ref: str

    def __post_init__(self) -> None:
        for name in ("occurrence_id", "root", "relative_locator", "custody_ref"):
            _text(getattr(self, name), name)
        if not _valid_relative_locator(self.relative_locator):
            raise GrantContractError("relative_locator must be a literal, non-traversing relative locator")

    def to_dict(self) -> dict[str, str]:
        return {"occurrence_id": self.occurrence_id, "root": self.root, "relative_locator": self.relative_locator, "custody_ref": self.custody_ref}


@dataclass(frozen=True)
class DiscoverScope:
    proposal_digest: str
    members: tuple[DiscoverMember, ...]

    def __post_init__(self) -> None:
        _validate_discover_scope(self.proposal_digest, self.members)

    def to_dict(self) -> dict[str, Any]:
        return {"proposal_digest": self.proposal_digest, "members": [x.to_dict() for x in self.members]}


@dataclass(frozen=True)
class ProcessScope:
    manifest_digest: str
    revision_scope: tuple[str, ...]
    attempt_id: str
    generation_id: str
    model_id: str
    processor_id: str
    semantic_space_id: str
    output_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_sha256(self.manifest_digest, "manifest_digest")
        for field in ("revision_scope", "output_scope"):
            _unique_tuple(getattr(self, field), field)
        for field in ("attempt_id", "generation_id", "model_id", "processor_id", "semantic_space_id"):
            _text(getattr(self, field), field)

    def to_dict(self) -> dict[str, Any]:
        return {"manifest_digest": self.manifest_digest, "revision_scope": list(self.revision_scope), "attempt_id": self.attempt_id, "generation_id": self.generation_id, "model_id": self.model_id, "processor_id": self.processor_id, "semantic_space_id": self.semantic_space_id, "output_scope": list(self.output_scope)}


@dataclass(frozen=True)
class CacheReadScope:
    generation_id: str
    generation_digest: str
    revision_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        _text(self.generation_id, "generation_id")
        _validate_sha256(self.generation_digest, "generation_digest")
        _unique_tuple(self.revision_scope, "revision_scope")

    def to_dict(self) -> dict[str, Any]:
        return {"generation_id": self.generation_id, "generation_digest": self.generation_digest, "revision_scope": list(self.revision_scope)}


@dataclass(frozen=True)
class ProjectionReadScope(CacheReadScope):
    projection_scope: tuple[str, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        _unique_tuple(self.projection_scope, "projection_scope")

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "projection_scope": list(self.projection_scope)}


_LOCAL_V2_FIELDS = frozenset({
    "operator_id", "session_id", "session_namespace", "application_commit", "application_tree",
    "implementation_digests", "model_revision", "model_inventory_sha256", "weights_sha256",
    "processor_digest", "runtime_lock_sha256", "package_set_sha256", "representation_version",
    "effective_modality_config_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
    "source_id", "source_revision", "source_rights_grant_sha256", "index_root_id", "generation_id",
    "revision_id", "admission_receipt_sha256", "max_model_loads", "max_queries", "max_encoded_inputs",
    "max_wall_clock_seconds", "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
})
_SOURCE_RIGHTS_FIELDS = frozenset({
    "owner_manifest_sha256", "source_id", "source_revision", "source_sha256", "authorization_ref",
    "permitted_operations",
})
_OUTPUT_ATTESTATION_FIELDS = frozenset({
    "owner_manifest_sha256", "source_id", "source_revision", "source_rights_grant_sha256",
    "build_attempt_id", "generation_id", "revision_id", "output_inventory_sha256", "seal_sha256",
    "representation_version", "effective_modality_config_sha256", "profile_fingerprint",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
})
_RESOURCE_CEILINGS = (
    "max_model_loads", "max_queries", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
)
_LOCAL_V2_DIGESTS = (
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256", "package_set_sha256",
    "effective_modality_config_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
    "source_rights_grant_sha256", "admission_receipt_sha256",
)


def _validate_text_fields(value: object, fields: tuple[str, ...], label: str) -> None:
    for field in fields:
        _text(getattr(value, field), f"{label}.{field}")


def _validate_digest_fields(value: object, fields: tuple[str, ...], label: str) -> None:
    for field in fields:
        _validate_sha256(getattr(value, field), f"{label}.{field}")


@dataclass(frozen=True)
class LocalV2ServingScope:
    operator_id: str
    session_id: str
    session_namespace: str
    application_commit: str
    application_tree: str
    implementation_digests: Mapping[str, str]
    model_revision: str
    model_inventory_sha256: str
    weights_sha256: str
    processor_digest: str
    runtime_lock_sha256: str
    package_set_sha256: str
    representation_version: str
    effective_modality_config_sha256: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    source_id: str
    source_revision: str
    source_rights_grant_sha256: str
    index_root_id: str
    generation_id: str
    revision_id: str
    admission_receipt_sha256: str
    max_model_loads: int
    max_queries: int
    max_encoded_inputs: int
    max_wall_clock_seconds: int
    max_rss_bytes: int
    max_mps_driver_bytes: int
    max_temp_bytes: int

    def __post_init__(self) -> None:
        text_fields = tuple(_LOCAL_V2_FIELDS - set(_LOCAL_V2_DIGESTS) - set(_RESOURCE_CEILINGS) - {"implementation_digests", "application_commit", "application_tree"})
        _validate_text_fields(self, text_fields, "local_v2_scope")
        if self.representation_version != "direct-modality-v2":
            raise GrantContractError("local_v2_scope representation_version must be direct-modality-v2")
        for name in ("application_commit", "application_tree"):
            if type(getattr(self, name)) is not str or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", getattr(self, name)):
                raise GrantContractError(f"local_v2_scope.{name} must be a full lowercase Git object ID")
        _validate_digest_fields(self, _LOCAL_V2_DIGESTS, "local_v2_scope")
        if (type(self.index_root_id) is not str or not Path(self.index_root_id).is_absolute()
                or str(Path(self.index_root_id)) != self.index_root_id
                or any(part in {".", ".."} for part in Path(self.index_root_id).parts)):
            raise GrantContractError("local_v2_scope.index_root_id must be a canonical absolute index root")
        digests = self.implementation_digests
        if not isinstance(digests, Mapping) or not digests:
            raise GrantContractError("local_v2_scope.implementation_digests must be a non-empty mapping")
        copied: dict[str, str] = {}
        for path, digest in digests.items():
            _text(path, "implementation_digests.path")
            if not _valid_relative_locator(path):
                raise GrantContractError("implementation digest paths must be safe relative paths")
            _validate_sha256(digest, f"implementation_digests.{path}")
            copied[path] = digest
        object.__setattr__(self, "implementation_digests", MappingProxyType(copied))
        for field in _RESOURCE_CEILINGS:
            value = getattr(self, field)
            if type(value) is not int or value <= 0:
                raise GrantContractError(f"{field} must be a positive integer")
        if self.max_model_loads != 1:
            raise GrantContractError("local_v2_scope max_model_loads must be exactly one")

    def to_dict(self) -> dict[str, Any]:
        return {name: dict(self.implementation_digests) if name == "implementation_digests" else getattr(self, name) for name in _LOCAL_V2_FIELDS}


@dataclass(frozen=True)
class ExactQueryCommitment:
    schema_id: str
    algorithm: str
    digest: str

    def __post_init__(self) -> None:
        if self.schema_id != "vip07.local-v2-exact-query.v1" or self.algorithm != "SHA-256":
            raise GrantContractError("unsupported exact-query commitment schema")
        _validate_sha256(self.digest, "exact_query_commitment.digest")

    def to_dict(self) -> dict[str, str]:
        return {"schema_id": self.schema_id, "algorithm": self.algorithm, "digest": self.digest}


@dataclass(frozen=True)
class LocalV2ServingExactQueryScope(LocalV2ServingScope):
    exact_query_commitment: ExactQueryCommitment

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self.exact_query_commitment) is not ExactQueryCommitment:
            raise GrantContractError("exact query commitment must use the closed typed contract")

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "exact_query_commitment": self.exact_query_commitment.to_dict()}


_ORDINARY_V2_BUILD_FIELDS = frozenset({
    "schema_id", "source_id", "source_revision", "source_sha256", "source_rights_grant_sha256",
    "workload_sha256", "window_fingerprints", "prepared_frame_ids", "pts_timebase_evidence_sha256",
    "application_commit", "application_tree", "implementation_digests", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "representation_version", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint", "attempt_id", "reservation_id",
    "output_root", "generation_id", "revision_id", "valid_from", "expires_at",
    "status_snapshot_sha256", "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
})


_MEDIA_PRESENTATION_FIELDS = frozenset({
    "schema_id", "occurrence_id", "startup_identity_sha256", "completion_sha256",
    "terminal_commitment_sha256", "workload_sha256", "pts_timebase_evidence_sha256",
    "source_id", "source_revision", "source_sha256", "stream_index", "window_fingerprints",
    "prepared_frame_ids", "prepared_root", "prepared_root_device", "prepared_root_inode",
    "derivative_cache_root", "derivative_cache_root_device", "derivative_cache_root_inode",
    "status_snapshot_sha256", "profiles", "max_encoded_bytes", "max_decoded_pixels",
    "max_parent_bytes", "max_decode_tasks", "evidence_domain",
})


@dataclass(frozen=True)
class MediaPresentationScope:
    """Closed synthetic media grant scope; it conveys no runtime capability by itself."""

    schema_id: str
    occurrence_id: str
    startup_identity_sha256: str
    completion_sha256: str
    terminal_commitment_sha256: str
    workload_sha256: str
    pts_timebase_evidence_sha256: str
    source_id: str
    source_revision: str
    source_sha256: str
    stream_index: int
    window_fingerprints: tuple[str, ...]
    prepared_frame_ids: tuple[str, ...]
    prepared_root: str
    prepared_root_device: int
    prepared_root_inode: int
    derivative_cache_root: str
    derivative_cache_root_device: int
    derivative_cache_root_inode: int
    status_snapshot_sha256: str
    profiles: tuple[str, ...]
    max_encoded_bytes: int
    max_decoded_pixels: int
    max_parent_bytes: int
    max_decode_tasks: int
    evidence_domain: str

    def __post_init__(self) -> None:
        if self.schema_id != "vip_fvs.media-presentation.v1":
            raise GrantContractError("unsupported media presentation scope schema")
        for name in ("occurrence_id", "source_id", "source_revision"):
            _text(getattr(self, name), f"media_presentation.{name}")
        for name in ("startup_identity_sha256", "completion_sha256", "terminal_commitment_sha256",
                     "workload_sha256", "pts_timebase_evidence_sha256", "source_sha256", "status_snapshot_sha256"):
            _validate_sha256(getattr(self, name), f"media_presentation.{name}")
        if type(self.stream_index) is not int or self.stream_index < 0:
            raise GrantContractError("media presentation stream_index must be a non-negative integer")
        if (not isinstance(self.window_fingerprints, tuple) or not self.window_fingerprints
                or not isinstance(self.prepared_frame_ids, tuple) or not self.prepared_frame_ids):
            raise GrantContractError("media presentation windows and frames must be non-empty tuples")
        for digest in self.window_fingerprints:
            _validate_sha256(digest, "media_presentation.window_fingerprints")
        for frame_id in self.prepared_frame_ids:
            _text(frame_id, "media_presentation.prepared_frame_ids")
        if (len(set(self.window_fingerprints)) != len(self.window_fingerprints)
                or len(set(self.prepared_frame_ids)) != len(self.prepared_frame_ids)):
            raise GrantContractError("media presentation window and frame identities must be unique")
        roots = (self.prepared_root, self.derivative_cache_root)
        for root in roots:
            if (type(root) is not str or not Path(root).is_absolute() or str(Path(root)) != root
                    or any(part in {".", ".."} for part in Path(root).parts)):
                raise GrantContractError("media presentation roots must be canonical absolute paths")
        if self.prepared_root == self.derivative_cache_root:
            raise GrantContractError("prepared and derivative cache roots must be distinct")
        for name in ("prepared_root_device", "prepared_root_inode", "derivative_cache_root_device", "derivative_cache_root_inode"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise GrantContractError(f"{name} must be a non-negative integer")
        if ((self.prepared_root_device, self.prepared_root_inode)
                == (self.derivative_cache_root_device, self.derivative_cache_root_inode)):
            raise GrantContractError("prepared and derivative cache root identities must be distinct")
        if not isinstance(self.profiles, tuple) or not self.profiles or len(set(self.profiles)) != len(self.profiles):
            raise GrantContractError("media presentation profiles must be a non-empty unique tuple")
        if tuple(sorted(self.profiles)) != self.profiles or set(self.profiles) - {"CARD", "SELECTED"}:
            raise GrantContractError("media presentation profiles must be canonical bounded profiles")
        limits = {"max_encoded_bytes": (1, 40_960), "max_decoded_pixels": (1, 1_000_000),
                  "max_parent_bytes": (1, 20 * 1024 * 1024), "max_decode_tasks": (1, 2)}
        for name, (minimum, maximum) in limits.items():
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise GrantContractError(f"{name} exceeds the fixed media presentation bound")
        if self.evidence_domain not in {"SYNTHETIC_FIXTURE", "REAL"}:
            raise GrantContractError("unsupported media presentation evidence domain")

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in _MEDIA_PRESENTATION_FIELDS}
_BUILD_DIGEST_FIELDS = frozenset({
    "source_sha256", "source_rights_grant_sha256", "workload_sha256", "pts_timebase_evidence_sha256",
    "effective_modality_config_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
    "status_snapshot_sha256", "model_inventory_sha256", "weights_sha256", "processor_digest",
    "runtime_lock_sha256", "package_set_sha256",
})
_BUILD_CEILINGS = (
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
)


@dataclass(frozen=True)
class OrdinaryV2BuildScope:
    schema_id: str
    source_id: str
    source_revision: str
    source_sha256: str
    source_rights_grant_sha256: str
    workload_sha256: str
    window_fingerprints: tuple[str, ...]
    prepared_frame_ids: tuple[str, ...]
    pts_timebase_evidence_sha256: str
    application_commit: str
    application_tree: str
    implementation_digests: Mapping[str, str]
    model_revision: str
    model_inventory_sha256: str
    weights_sha256: str
    processor_digest: str
    runtime_lock_sha256: str
    package_set_sha256: str
    representation_version: str
    effective_modality_config_sha256: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    attempt_id: str
    reservation_id: str
    output_root: str
    generation_id: str
    revision_id: str
    valid_from: str
    expires_at: str
    status_snapshot_sha256: str
    max_model_loads: int
    max_encoded_inputs: int
    max_wall_clock_seconds: int
    max_rss_bytes: int
    max_mps_driver_bytes: int
    max_temp_bytes: int

    def __post_init__(self) -> None:
        if self.schema_id != "vip07.ordinary-v2-build.v1":
            raise GrantContractError("unsupported ordinary V2 BUILD schema")
        for name in ("source_id", "source_revision", "model_revision", "attempt_id", "reservation_id", "generation_id", "revision_id"):
            _text(getattr(self, name), f"ordinary_v2_build.{name}")
        for name in _BUILD_DIGEST_FIELDS:
            _validate_sha256(getattr(self, name), f"ordinary_v2_build.{name}")
        for name in ("application_commit", "application_tree"):
            if type(getattr(self, name)) is not str or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", getattr(self, name)):
                raise GrantContractError(f"ordinary_v2_build.{name} must be a full lowercase Git object ID")
        if self.representation_version != "direct-modality-v2":
            raise GrantContractError("ordinary V2 BUILD requires direct-modality-v2")
        _timestamp(self.valid_from, "ordinary_v2_build.valid_from")
        _timestamp(self.expires_at, "ordinary_v2_build.expires_at")
        if self.expires_at <= self.valid_from:
            raise GrantContractError("ordinary V2 BUILD expires_at must follow valid_from")
        root = self.output_root
        if (type(root) is not str or not Path(root).is_absolute() or str(Path(root)) != root
                or any(part in {".", ".."} for part in Path(root).parts)):
            raise GrantContractError("ordinary V2 BUILD output_root must be a canonical absolute path")
        if not isinstance(self.implementation_digests, Mapping) or not self.implementation_digests:
            raise GrantContractError("ordinary V2 BUILD implementation_digests must be non-empty")
        digests: dict[str, str] = {}
        for path, digest in self.implementation_digests.items():
            _text(path, "ordinary_v2_build.implementation_digests.path")
            if not _valid_relative_locator(path):
                raise GrantContractError("ordinary V2 BUILD implementation digest path is unsafe")
            _validate_sha256(digest, f"ordinary_v2_build.implementation_digests.{path}")
            digests[path] = digest
        object.__setattr__(self, "implementation_digests", MappingProxyType(digests))
        if (not isinstance(self.window_fingerprints, tuple) or not self.window_fingerprints
                or not isinstance(self.prepared_frame_ids, tuple) or not self.prepared_frame_ids):
            raise GrantContractError("ordinary V2 BUILD windows and prepared frames must be non-empty")
        for digest in self.window_fingerprints:
            _validate_sha256(digest, "ordinary_v2_build.window_fingerprints")
        for frame_id in self.prepared_frame_ids:
            _text(frame_id, "ordinary_v2_build.prepared_frame_ids")
        if len(set(self.window_fingerprints)) != len(self.window_fingerprints) or len(set(self.prepared_frame_ids)) != len(self.prepared_frame_ids):
            raise GrantContractError("ordinary V2 BUILD window identities must be unique")
        for name in _BUILD_CEILINGS:
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise GrantContractError(f"{name} must be a positive integer")
        if self.max_model_loads != 1 or self.max_encoded_inputs < len(self.window_fingerprints):
            raise GrantContractError("ordinary V2 BUILD constructor or input ceiling is insufficient")

    def to_dict(self) -> dict[str, Any]:
        return {name: (dict(self.implementation_digests) if name == "implementation_digests" else getattr(self, name))
                for name in _ORDINARY_V2_BUILD_FIELDS}


@dataclass(frozen=True)
class OrdinaryV2SourceRightsScope:
    owner_manifest_sha256: str
    source_id: str
    source_revision: str
    source_sha256: str
    authorization_ref: str
    permitted_operations: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_text_fields(self, ("source_id", "source_revision", "authorization_ref"), "source_rights_scope")
        _validate_digest_fields(self, ("owner_manifest_sha256", "source_sha256"), "source_rights_scope")
        _unique_tuple(self.permitted_operations, "permitted_operations")
        if tuple(sorted(self.permitted_operations)) != self.permitted_operations or set(self.permitted_operations) - {"READ_FOR_INDEX", "LOCAL_VIDEO_SEARCH"}:
            raise GrantContractError("permitted_operations must be canonical supported source-rights operations")

    def to_dict(self) -> dict[str, Any]:
        return {"owner_manifest_sha256": self.owner_manifest_sha256, "source_id": self.source_id, "source_revision": self.source_revision,
                "source_sha256": self.source_sha256, "authorization_ref": self.authorization_ref,
                "permitted_operations": list(self.permitted_operations)}


@dataclass(frozen=True)
class OrdinaryV2OutputAttestationScope:
    owner_manifest_sha256: str
    source_id: str
    source_revision: str
    source_rights_grant_sha256: str
    build_attempt_id: str
    generation_id: str
    revision_id: str
    output_inventory_sha256: str
    seal_sha256: str
    representation_version: str
    effective_modality_config_sha256: str
    profile_fingerprint: str
    model_inventory_sha256: str
    weights_sha256: str
    processor_digest: str
    runtime_lock_sha256: str

    def __post_init__(self) -> None:
        digests = ("owner_manifest_sha256", "source_rights_grant_sha256", "output_inventory_sha256", "seal_sha256",
                   "effective_modality_config_sha256", "profile_fingerprint", "model_inventory_sha256", "weights_sha256",
                   "processor_digest", "runtime_lock_sha256")
        _validate_digest_fields(self, digests, "output_attestation_scope")
        _validate_text_fields(self, ("source_id", "source_revision", "build_attempt_id", "generation_id", "revision_id", "representation_version"), "output_attestation_scope")
        if self.representation_version != "direct-modality-v2":
            raise GrantContractError("output_attestation_scope representation_version must be direct-modality-v2")

    def to_dict(self) -> dict[str, Any]:
        return {field: getattr(self, field) for field in _OUTPUT_ATTESTATION_FIELDS}


@dataclass(frozen=True)
class OrdinaryV2OutputAttestationScopeV2(OrdinaryV2OutputAttestationScope):
    """Versioned BUILD provenance binding; v1 canonical signing bytes remain unchanged."""

    scope_schema_id: str
    build_evidence_sha256: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.scope_schema_id != "vip07.ordinary-v2-output-attestation.v2":
            raise GrantContractError("unsupported ordinary V2 output attestation scope schema")
        _validate_sha256(self.build_evidence_sha256, "output_attestation.build_evidence_sha256")

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(), "scope_schema_id": self.scope_schema_id,
            "build_evidence_sha256": self.build_evidence_sha256,
        }


_PURPOSE_OPS = {
    "DISCOVER": ("DISCOVER", "HASH", "PROBE"), "PROCESS": ("PROCESS",), "CACHE_READ": ("CACHE_READ",),
    "PROJECTION_READ": ("PROJECTION_READ",), "LOCAL_V2_SERVING": ("LOCAL_V2_SERVING",),
    "ORDINARY_V2_SOURCE_RIGHTS": ("ORDINARY_V2_SOURCE_RIGHTS",),
    "ORDINARY_V2_OUTPUT_ATTESTATION": ("ORDINARY_V2_OUTPUT_ATTESTATION",),
    "ORDINARY_V2_BUILD": ("ORDINARY_V2_BUILD",),
    "MEDIA_PRESENTATION": ("MEDIA_PRESENTATION_READ",),
}
_PURPOSE_SCOPE = {
    "DISCOVER": DiscoverScope, "PROCESS": ProcessScope, "CACHE_READ": CacheReadScope, "PROJECTION_READ": ProjectionReadScope,
    "LOCAL_V2_SERVING": LocalV2ServingScope, "ORDINARY_V2_SOURCE_RIGHTS": OrdinaryV2SourceRightsScope,
    "ORDINARY_V2_OUTPUT_ATTESTATION": OrdinaryV2OutputAttestationScope,
    "ORDINARY_V2_BUILD": OrdinaryV2BuildScope,
    "MEDIA_PRESENTATION": MediaPresentationScope,
}


def _validate_payload_identity(payload: GrantPayload) -> None:
    _validate_schema_domain(payload.schema_version, payload.signature_domain)
    for field in ("grant_id", "issuer_ref", "retention_scope"):
        _text(getattr(payload, field), field)
    _validate_issuer_fingerprint(payload.issuer_fingerprint)
    _validate_grant_times(payload.issued_at, payload.expires_at)


def _validate_schema_domain(schema_version: str, signature_domain: str) -> None:
    if schema_version != _SCHEMA or signature_domain != _DOMAIN:
        raise GrantContractError("unsupported schema version or signature domain")


def _validate_issuer_fingerprint(fingerprint: str) -> None:
    if not isinstance(fingerprint, str) or not _HEX.fullmatch(fingerprint):
        raise GrantContractError("issuer_fingerprint must be lowercase SHA-256 hex")


def _validate_grant_times(issued_at: str, expires_at: str) -> None:
    _timestamp(issued_at, "issued_at")
    _timestamp(expires_at, "expires_at")
    if expires_at <= issued_at:
        raise GrantContractError("expires_at must follow issued_at")


def _validate_discover_scope(proposal_digest: str, members: tuple[DiscoverMember, ...]) -> None:
    _validate_proposal_digest(proposal_digest)
    _validate_discover_members(members)


def _validate_proposal_digest(value: str) -> None:
    _validate_sha256(value, "proposal_digest")


def _validate_sha256(value: str, label: str) -> None:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise GrantContractError(f"{label} must be lowercase SHA-256 hex")


def _validate_discover_members(members: tuple[DiscoverMember, ...]) -> None:
    _require_discover_member_values(members)
    _require_unique_occurrences(members)


def _require_discover_member_values(members: tuple[DiscoverMember, ...]) -> None:
    if not isinstance(members, tuple) or not members:
        raise GrantContractError("members must be a non-empty ordered tuple")
    if any(not isinstance(member, DiscoverMember) for member in members):
        raise GrantContractError("members must contain only DiscoverMember values")


def _require_unique_occurrences(members: tuple[DiscoverMember, ...]) -> None:
    occurrence_ids = tuple(member.occurrence_id for member in members)
    if len(set(occurrence_ids)) != len(occurrence_ids):
        raise GrantContractError("member occurrence ids must be unique")


def _validate_payload_permissions(payload: GrantPayload) -> None:
    if not isinstance(payload.purpose, str) or payload.purpose not in _PURPOSE_OPS:
        raise GrantContractError("unsupported grant purpose")
    if payload.purpose == "LOCAL_V2_SERVING":
        allowed_scope_types = (_PURPOSE_SCOPE[payload.purpose], LocalV2ServingExactQueryScope)
    elif payload.purpose == "ORDINARY_V2_OUTPUT_ATTESTATION":
        allowed_scope_types = (_PURPOSE_SCOPE[payload.purpose], OrdinaryV2OutputAttestationScopeV2)
    else:
        allowed_scope_types = (_PURPOSE_SCOPE[payload.purpose],)
    if type(payload.scope) not in allowed_scope_types:
        raise GrantContractError("purpose and typed scope do not match")
    if payload.purpose == "MEDIA_PRESENTATION":
        allowed_operations = {
            ("MEDIA_PRESENTATION_READ",),
            ("MEDIA_DERIVATIVE_PUBLISH",),
            ("MEDIA_DERIVATIVE_PUBLISH", "MEDIA_PRESENTATION_READ"),
        }
        if payload.operations not in allowed_operations:
            raise GrantContractError("operations do not match exact media presentation permissions")
        if payload.artifact_types != ("media_presentation",):
            raise GrantContractError("media presentation artifact_types must be exact")
    elif payload.operations != _PURPOSE_OPS[payload.purpose]:
        raise GrantContractError("operations do not match exact purpose permissions")


@dataclass(frozen=True)
class GrantPayload:
    schema_version: str
    signature_domain: str
    grant_id: str
    issuer_ref: str
    issuer_fingerprint: str
    issued_at: str
    expires_at: str
    purpose: str
    operations: tuple[str, ...]
    artifact_types: tuple[str, ...]
    boundary: str
    retention_scope: str
    scope: (DiscoverScope | ProcessScope | CacheReadScope | ProjectionReadScope | LocalV2ServingScope
            | LocalV2ServingExactQueryScope | OrdinaryV2SourceRightsScope | OrdinaryV2OutputAttestationScope
            | OrdinaryV2BuildScope | MediaPresentationScope)

    def __post_init__(self) -> None:
        _validate_payload_identity(self)
        _validate_payload_permissions(self)
        _unique_tuple(self.artifact_types, "artifact_types")
        if self.boundary != "LOCAL_ONLY":
            raise GrantContractError("only LOCAL_ONLY grants are supported")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": self.schema_version, "signature_domain": self.signature_domain, "grant_id": self.grant_id, "issuer_ref": self.issuer_ref, "issuer_fingerprint": self.issuer_fingerprint, "issued_at": self.issued_at, "expires_at": self.expires_at, "purpose": self.purpose, "operations": list(self.operations), "artifact_types": list(self.artifact_types), "boundary": self.boundary, "retention_scope": self.retention_scope, "scope": self.scope.to_dict()}

    def to_signing_bytes(self) -> bytes:
        return SIGNING_DOMAIN_PREFIX + canonical_bytes(self.to_dict())


@dataclass(frozen=True)
class GrantEnvelope:
    algorithm: str
    payload: GrantPayload
    signature: bytes

    def __post_init__(self) -> None:
        if self.algorithm != ALGORITHM:
            raise GrantContractError("unsupported signature algorithm")
        if not isinstance(self.signature, bytes) or not self.signature:
            raise GrantContractError("signature must be non-empty bytes")

    def to_bytes(self) -> bytes:
        return canonical_bytes({"algorithm": self.algorithm, "payload": self.payload.to_dict(), "signature": base64.b64encode(self.signature).decode("ascii")})


@dataclass(frozen=True)
class ExpectedGrantScope:
    purpose: str
    operations: tuple[str, ...]
    artifact_types: tuple[str, ...]
    retention_scope: str
    scope: (DiscoverScope | ProcessScope | CacheReadScope | ProjectionReadScope | LocalV2ServingScope
            | LocalV2ServingExactQueryScope | OrdinaryV2SourceRightsScope
            | OrdinaryV2OutputAttestationScope | OrdinaryV2BuildScope | MediaPresentationScope)


@dataclass(frozen=True)
class TrustAnchor:
    issuer_ref: str
    fingerprint: str
    public_key: bytes


def fingerprint_public_key(public_key: bytes) -> str:
    if not isinstance(public_key, bytes) or not public_key:
        raise GrantContractError("public key must be non-empty bytes")
    return hashlib.sha256(b"VIP-SOURCE-AUTHORITY-KEY/v1\x00" + public_key).hexdigest()


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise GrantContractError(f"duplicate JSON field {key}")
        result[key] = value
    return result


def _discover_scope(obj: dict[str, Any]) -> DiscoverScope:
    if set(obj) != {"proposal_digest", "members"} or not isinstance(obj["members"], list):
        raise GrantContractError("invalid DISCOVER scope fields")
    members = []
    expected = {"occurrence_id", "root", "relative_locator", "custody_ref"}
    for member in obj["members"]:
        if not isinstance(member, dict) or set(member) != expected:
            raise GrantContractError("invalid DISCOVER member fields")
        members.append(DiscoverMember(**member))
    return DiscoverScope(obj["proposal_digest"], tuple(members))


_SCOPE_FIELDS = {
    "PROCESS": {"manifest_digest", "revision_scope", "attempt_id", "generation_id", "model_id", "processor_id", "semantic_space_id", "output_scope"},
    "CACHE_READ": {"generation_id", "generation_digest", "revision_scope"},
    "PROJECTION_READ": {"generation_id", "generation_digest", "revision_scope", "projection_scope"},
    "LOCAL_V2_SERVING": _LOCAL_V2_FIELDS,
    "ORDINARY_V2_SOURCE_RIGHTS": _SOURCE_RIGHTS_FIELDS,
    "ORDINARY_V2_OUTPUT_ATTESTATION": _OUTPUT_ATTESTATION_FIELDS,
    "ORDINARY_V2_BUILD": _ORDINARY_V2_BUILD_FIELDS,
    "MEDIA_PRESENTATION": _MEDIA_PRESENTATION_FIELDS,
}


def _tuple_scope_fields(values: dict[str, Any]) -> dict[str, Any]:
    for field in ("revision_scope", "output_scope", "projection_scope", "permitted_operations",
                  "window_fingerprints", "prepared_frame_ids", "profiles"):
        if field in values:
            if not isinstance(values[field], list):
                raise GrantContractError(f"{field} must be an array")
            values[field] = tuple(values[field])
    return values


def _scope_from_dict(purpose: str, obj: Any) -> Any:
    if not isinstance(obj, dict):
        raise GrantContractError("scope must be an object")
    if purpose == "DISCOVER":
        return _discover_scope(obj)
    exact_query = False
    if purpose == "LOCAL_V2_SERVING" and isinstance(obj.get("implementation_digests"), dict):
        exact_query = "exact_query_commitment" in obj
        scope_fields = _LOCAL_V2_FIELDS | ({"exact_query_commitment"} if exact_query else set())
    elif (purpose == "ORDINARY_V2_OUTPUT_ATTESTATION"
          and obj.get("scope_schema_id") == "vip07.ordinary-v2-output-attestation.v2"):
        scope_fields = _OUTPUT_ATTESTATION_FIELDS | {"scope_schema_id", "build_evidence_sha256"}
    else:
        scope_fields = _SCOPE_FIELDS[purpose]
    if set(obj) != scope_fields:
        raise GrantContractError(f"invalid {purpose} scope fields")
    values = _tuple_scope_fields(dict(obj))
    if purpose == "LOCAL_V2_SERVING" and exact_query:
        commitment = values["exact_query_commitment"]
        if not isinstance(commitment, dict) or set(commitment) != {"schema_id", "algorithm", "digest"}:
            raise GrantContractError("invalid exact-query commitment fields")
        values["exact_query_commitment"] = ExactQueryCommitment(**commitment)
        return LocalV2ServingExactQueryScope(**values)
    if purpose == "ORDINARY_V2_OUTPUT_ATTESTATION" and "scope_schema_id" in values:
        return OrdinaryV2OutputAttestationScopeV2(**values)
    return _PURPOSE_SCOPE[purpose](**values)


def _payload_from_dict(obj: Any) -> GrantPayload:
    values = _require_payload_fields(obj)
    purpose = _require_purpose(values["purpose"])
    values = _payload_tuples(values)
    values["scope"] = _scope_from_dict(purpose, values["scope"])
    return GrantPayload(**values)


def _require_payload_fields(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict) or set(obj) != _PAYLOAD_FIELDS:
        raise GrantContractError("invalid payload fields")
    return dict(obj)


def _require_purpose(value: Any) -> str:
    if not isinstance(value, str) or value not in _PURPOSE_SCOPE:
        raise GrantContractError("unsupported grant purpose")
    return value


def _payload_tuples(values: dict[str, Any]) -> dict[str, Any]:
    for field in ("operations", "artifact_types"):
        if not isinstance(values[field], list):
            raise GrantContractError(f"{field} must be an array")
        values[field] = tuple(values[field])
    return values


_PAYLOAD_FIELDS = {"schema_version", "signature_domain", "grant_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at", "purpose", "operations", "artifact_types", "boundary", "retention_scope", "scope"}


def _parse_json(raw: bytes) -> Any:
    try:
        def reject_constant(value: str) -> None:
            raise GrantContractError(f"invalid constant {value}")

        return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object, parse_constant=reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise GrantContractError("invalid UTF-8 JSON envelope") from exc


def _decode_signature(value: Any) -> bytes:
    if not isinstance(value, str):
        raise GrantContractError("signature must be base64 text")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise GrantContractError("invalid signature encoding") from exc


def _validate_envelope_fields(doc: Any) -> dict[str, Any]:
    if not isinstance(doc, dict) or set(doc) != {"algorithm", "payload", "signature"}:
        raise GrantContractError("invalid envelope fields")
    if doc["algorithm"] != ALGORITHM:
        raise GrantContractError("unsupported signature algorithm")
    return doc


def _build_envelope(doc: dict[str, Any]) -> GrantEnvelope:
    payload = _payload_from_dict(doc["payload"])
    signature = _decode_signature(doc["signature"])
    return GrantEnvelope(ALGORITHM, payload, signature)


def parse_envelope(raw: bytes) -> GrantEnvelope:
    if not isinstance(raw, bytes):
        raise GrantContractError("envelope must be bytes")
    doc = _parse_json(raw)
    env = _build_envelope(_validate_envelope_fields(doc))
    if env.to_bytes() != raw:
        raise GrantContractError("envelope is not canonical JSON")
    return env

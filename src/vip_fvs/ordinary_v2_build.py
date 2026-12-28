"""Ordinary V2 BUILD composition boundary."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import json
import multiprocessing
import os
import fcntl
import resource
import select
import signal
import stat
import struct
import subprocess
import sys
import time
from pathlib import Path
from types import MappingProxyType
from typing import Sequence

from gate0.canonical_json import canonical_bytes


_EVIDENCE_FIELDS = frozenset({
    "schema_id", "classification", "release_sha256", "source_rights_sha256",
    "source_rights_trust_config_sha256", "source_rights_trust_status_sha256", "source_id", "source_revision",
    "build_trust_config_sha256", "build_trust_status_sha256", "attempt_id",
    "derived_reservation_id", "signed_reservation_id", "reservation_record_sha256",
    "constructor_claim_sha256", "precall_binding_sha256", "workload_sha256",
    "window_fingerprints", "prepared_frame_ids", "pts_timebase_evidence_sha256",
    "application_commit", "application_tree", "implementation_digests", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
    "video_profile_fingerprint", "encoded_input_count", "constructor_count",
    "resource_observations", "resource_ceilings", "terminal_disposition", "output_root",
    "generation_id", "revision_id", "output_inventory_sha256", "seal_raw_sha256",
})
_EVIDENCE_DIGESTS = frozenset(name for name in _EVIDENCE_FIELDS if name.endswith("sha256"))
_EVIDENCE_RESOURCE_OBSERVATIONS = frozenset({"rss_bytes", "mps_driver_bytes", "temp_bytes"})
_EVIDENCE_RESOURCE_CEILINGS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_STARTUP_SCHEMA = "vip07.ordinary-v2-build-startup.v1"
_REQUIRED_BUILD_IMPLEMENTATIONS = frozenset({
    "src/vip_fvs/ordinary_v2_build.py",
    "src/vip_fvs/eg2_model_loader.py",
    "src/vip_fvs/eg2_candidate_identity.py",
    "src/vip_fvs/ordinary_v2_build_authority.py",
    "src/vip_fvs/ordinary_v2_output_evidence.py",
    "src/vip_fvs/ordinary_v2_admission.py",
    "src/vip_fvs/source_authority/contracts.py",
    "src/vip_fvs/local_v2_authority.py",
    "src/vip_fvs/eg2_qualification.py",
    "src/vip_fvs/pilot_runtime.py",
    "src/vip_fvs/eg2_runtime.py",
    "src/gate0/canonical_json.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/video_persistence.py",
})
_STARTUP_FIELDS = frozenset({
    "schema_id", "build_release", "build_trust", "source_rights", "expected_authority",
    "owner_manifest", "prepared_workload", "qualification", "application", "runtime", "output",
})
_STARTUP_BLOCK_FIELDS = {
    "build_release": frozenset({"path", "sha256"}),
    "build_trust": frozenset({"config_path", "config_sha256", "status_path", "status_sha256", "issuer_id", "fingerprint"}),
    "source_rights": frozenset({"path", "sha256", "trust"}),
    "trust": frozenset({"config_path", "config_sha256", "status_path", "status_sha256", "issuer_id", "fingerprint"}),
    "expected_authority": frozenset({
        "schema_id", "source_id", "source_revision", "source_sha256", "source_rights_grant_sha256", "workload_sha256",
        "window_fingerprints", "prepared_frame_ids", "pts_timebase_evidence_sha256", "application_commit", "application_tree",
        "implementation_digests", "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
        "runtime_lock_sha256", "package_set_sha256", "representation_version", "effective_modality_config_sha256",
        "point_profile_fingerprint", "video_profile_fingerprint", "attempt_id", "reservation_id", "output_root",
        "generation_id", "revision_id", "valid_from", "expires_at", "status_snapshot_sha256", "max_model_loads",
        "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
    }),
    "owner_manifest": frozenset({"path", "sha256", "authorization_ref"}),
    "prepared_workload": frozenset({"path", "sha256", "artifact_root"}),
    "qualification": frozenset({
        "preflight_path", "preflight_sha256", "receipt_path", "receipt_sha256", "binding_path", "binding_sha256",
        "binding_file_sha256",
    }),
    "application": frozenset({"commit", "tree", "implementation_digests"}),
    "runtime": frozenset({"model_root", "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
                          "runtime_lock_sha256", "package_set_sha256", "effective_modality_config_sha256",
                          "point_profile_fingerprint", "video_profile_fingerprint"}),
    "output": frozenset({"namespace", "index_root", "reservation_root"}),
}
_STARTUP_DIGEST_FIELDS = frozenset({
    "sha256", "config_sha256", "status_sha256", "fingerprint", "source_rights_sha256", "workload_sha256",
    "pts_timebase_evidence_sha256", "preflight_sha256", "receipt_sha256",
    "binding_sha256", "binding_file_sha256", "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
})
_STARTUP_PATH_FIELDS = frozenset({
    "path", "config_path", "status_path", "preflight_path", "receipt_path", "artifact_root", "index_root", "reservation_root", "model_root",
})
_STARTUP_TEXT_FIELDS = frozenset({
    "issuer_id", "attempt_id", "reservation_id", "namespace", "model_revision", "authorization_ref",
})
_PREPARED_WORKLOAD_SCHEMA = "vip07.ordinary-v2-prepared-workload.v1"
_PREPARED_WORKLOAD_DOMAIN = b"VIP07:ORDINARY-V2-PTS-TIMEBASE:v1\x00"
_PREPARED_WORKLOAD_FIELDS = frozenset({
    "schema_id", "source_identity", "declared_inventory", "video_build_spec", "occurrence_bindings", "windows",
})
_PREPARED_SOURCE_FIELDS = frozenset({"source_id", "source_revision_id", "source_sha256"})
_PREPARED_WINDOW_FIELDS = frozenset({"window", "window_fingerprint", "frames"})
_PREPARED_WINDOW_ID_FIELDS = frozenset({
    "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "construction_id", "sampling_policy_id", "sampling_policy_version",
})
_PREPARED_FRAME_FIELDS = frozenset({
    "frame_id", "pts", "decoded_input_sha256", "artifact_locator", "artifact_sha256", "media_type",
    "width", "height", "byte_length",
})
_PREPARED_SPEC_FIELDS = frozenset({
    "space", "policy", "runtime_identity", "declared_inventory", "expected_coverage", "revision_id",
    "qualification_mode", "video_storage_schema_version", "processor_receipt_schema_id", "seal_receipt_schema_id",
    "admission_receipt_schema_id",
})
_PREPARED_SPACE_FIELDS = frozenset({
    "schema_id", "model_identity", "processor_identity", "representation_kind", "encoder_contract_id",
    "d01_fingerprint", "dimension", "dtype", "normalization_tolerance",
})
_PREPARED_POLICY_FIELDS = frozenset({
    "schema_id", "window_construction_id", "sampling_policy_id", "sampling_policy_version", "preprocessing_id",
    "stream_selection_policy_id", "source_time_policy_id",
})
_PREPARED_INVENTORY_FIELDS = frozenset({
    "inventory_ordinal", "occurrence_id", "source_revision_id", "source_sha256", "authorization_ref",
})
_PREPARED_COVERAGE_FIELDS = frozenset({
    "expected_ordinal", "window_fingerprint", "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
    "timebase_num", "timebase_den", "construction_id", "sampling_policy_id", "sampling_policy_version",
    "occurrence_bindings",
})
_PREPARED_BINDING_FIELDS = frozenset({
    "occurrence_id", "source_revision_id", "authorization_ref", "temporal_binding_sha256",
})


class OrdinaryV2BuildDenied(ValueError):
    """An ordinary V2 BUILD failed its closed contract."""


@dataclass(frozen=True)
class OrdinaryV2BuildStartupConfig:
    """Loader-issued closed operator configuration; contains locators and pins, never proof objects."""

    _raw: bytes
    _sha256: str
    _value: MappingProxyType
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _STARTUP_CONFIG_SEAL or type(self._raw) is not bytes:
            raise TypeError("ordinary BUILD startup config is not loader-issued")

    @property
    def sha256(self) -> str:
        return self._sha256

    def to_bytes(self) -> bytes:
        return self._raw

    @property
    def expected_authority(self) -> MappingProxyType:
        return self._value["expected_authority"]

    @property
    def value(self) -> MappingProxyType:
        return self._value


_STARTUP_CONFIG_SEAL = object()


@dataclass(frozen=True)
class OrdinaryV2PreparedWorkload:
    """Canonical metadata handoff; prepared frame bytes remain outside this description."""

    _raw: bytes
    sha256: str
    pts_timebase_evidence_sha256: str
    manifest: MappingProxyType
    video_build_spec: object
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _PREPARED_WORKLOAD_SEAL or type(self._raw) is not bytes:
            raise TypeError("ordinary BUILD workload is not loader-issued")


_PREPARED_WORKLOAD_SEAL = object()


_HEX_CHARS = frozenset("0123456789abcdef")
_DOT_PARTS = frozenset({".", ".."})
_EMPTY_OR_DOT_PARTS = frozenset({"", ".", ".."})
_EXTRA_IMPLEMENTATION_LOCATORS = frozenset({
    "src/gate0/canonical_json.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/video_persistence.py",
})
_STARTUP_RUNTIME_SCOPE_FIELDS = (
    "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
    "runtime_lock_sha256", "package_set_sha256", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint",
)
_EVIDENCE_NON_TEXT_FIELDS = _EVIDENCE_DIGESTS | frozenset({
    "implementation_digests", "window_fingerprints", "prepared_frame_ids",
    "resource_observations", "resource_ceilings", "encoded_input_count", "constructor_count",
})
_EVIDENCE_TEXT_FIELDS = _EVIDENCE_FIELDS - _EVIDENCE_NON_TEXT_FIELDS
_EVIDENCE_TERMINAL_DISPOSITIONS = frozenset({
    "SUCCEEDED", "FAILED", "INTERRUPTED", "EXPIRED", "CANCELLED", "NOT_REAPED",
})


def _is_hex_digest(value: object, length: int = 64) -> bool:
    if type(value) is not str:
        return False
    if len(value) != length:
        return False
    return _HEX_CHARS.issuperset(value)


def _is_git_hex_digest(value: object) -> bool:
    if type(value) is not str:
        return False
    if len(value) not in (40, 64):
        return False
    return _HEX_CHARS.issuperset(value)


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_canonical_absolute_path(value: object) -> bool:
    if type(value) is not str:
        return False
    path = Path(value)
    if not path.is_absolute() or str(path) != value:
        return False
    return not _DOT_PARTS.intersection(path.parts)


def _is_safe_relative_locator(locator: object) -> bool:
    if not _is_nonempty_str(locator):
        return False
    if "\\" in locator:
        return False
    path = Path(locator)
    if path.is_absolute() or str(path) != locator:
        return False
    if not path.parts:
        return False
    return not _EMPTY_OR_DOT_PARTS.intersection(path.parts)


def _is_allowed_implementation_locator(locator: object) -> bool:
    if type(locator) is not str:
        return False
    if "\\" in locator or ".." in Path(locator).parts:
        return False
    return locator.startswith("src/vip_fvs/") or locator in _EXTRA_IMPLEMENTATION_LOCATORS


def _stat_identity(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
        info.st_size, info.st_mtime_ns, info.st_ctime_ns,
    )


def _read_fd_bounded(file_fd: int, max_bytes: int) -> bytearray:
    raw = bytearray()
    while len(raw) <= max_bytes:
        block = os.read(file_fd, min(64 * 1024, max_bytes + 1 - len(raw)))
        if not block:
            break
        raw.extend(block)
    return raw


def _fsync_directory_nofollow(directory: Path) -> None:
    dir_fd = os.open(
        directory,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _is_same_regular_inode(info: os.stat_result, expected: os.stat_result | None) -> bool:
    if expected is None:
        return False
    same_inode = (info.st_dev, info.st_ino) == (expected.st_dev, expected.st_ino)
    return same_inode and stat.S_ISREG(info.st_mode)


def _freeze_startup_value(value: object) -> object:
    if type(value) is dict:
        return MappingProxyType({key: _freeze_startup_value(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_freeze_startup_value(item) for item in value)
    return value


def _startup_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_DUPLICATE_FIELD")
        value[key] = item
    return value


def _parse_startup_config_raw(raw: bytes, expected_config_sha256: str) -> tuple[str, dict[str, object]]:
    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_IDENTITY_INVALID")
    if not _is_hex_digest(expected_config_sha256):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_IDENTITY_INVALID")
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != expected_config_sha256:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_DIGEST_MISMATCH")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_startup_json_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_JSON_INVALID") from exc
    if canonical_bytes(value) != raw:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_NONCANONICAL")
    if type(value) is not dict or set(value) != _STARTUP_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    if value["schema_id"] != _STARTUP_SCHEMA:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_SCHEMA_INVALID")
    return actual_sha256, value


def _validate_startup_structure(value: dict[str, object]) -> dict[str, object]:
    for section, allowed in _STARTUP_BLOCK_FIELDS.items():
        if section == "trust":
            continue
        container = value[section]
        if type(container) is not dict or set(container) != allowed:
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    rights_trust = value["source_rights"]["trust"]
    if type(rights_trust) is not dict or set(rights_trust) != _STARTUP_BLOCK_FIELDS["trust"]:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    return rights_trust


def _validate_startup_field(field: str, item: object) -> None:
    if field in _STARTUP_PATH_FIELDS:
        if not _is_canonical_absolute_path(item):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_PATH_IS_UNSAFE")
        return
    if field in _STARTUP_DIGEST_FIELDS:
        if not _is_hex_digest(item):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_DIGEST_INVALID")
        return
    if field in _STARTUP_TEXT_FIELDS and not _is_nonempty_str(item):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_TEXT_INVALID")


def _validate_startup_section_fields(value: dict[str, object], rights_trust: dict[str, object]) -> None:
    for section, allowed in _STARTUP_BLOCK_FIELDS.items():
        if section == "trust":
            continue
        section_mapping = value[section]
        for field in allowed:
            _validate_startup_field(field, section_mapping[field])
    for nested_field, item in rights_trust.items():
        _validate_startup_field(nested_field, item)


def _validate_startup_expectation_lists(expected_authority: dict[str, object]) -> None:
    for field in ("window_fingerprints", "prepared_frame_ids"):
        items = expected_authority[field]
        if type(items) is not list or not items:
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_LIST_INVALID")
        if any(not _is_nonempty_str(item) for item in items):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_LIST_INVALID")
        if len(items) != len(set(items)):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_LIST_INVALID")


def _validate_startup_cross_bindings(value: dict[str, object], expected_scope: object) -> None:
    expected_namespace = f"{expected_scope.generation_id}/{expected_scope.revision_id}"
    pairs = (
        (value["source_rights"]["sha256"], expected_scope.source_rights_grant_sha256),
        (value["prepared_workload"]["sha256"], expected_scope.workload_sha256),
        (value["application"]["commit"], expected_scope.application_commit),
        (value["application"]["tree"], expected_scope.application_tree),
        (value["application"]["implementation_digests"], dict(expected_scope.implementation_digests)),
        (value["output"]["index_root"], expected_scope.output_root),
        (value["output"]["namespace"], expected_namespace),
        (value["expected_authority"]["window_fingerprints"], list(expected_scope.window_fingerprints)),
        (value["expected_authority"]["prepared_frame_ids"], list(expected_scope.prepared_frame_ids)),
    )
    for actual, expected in pairs:
        if actual != expected:
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_CROSS_BINDING_MISMATCH")
    runtime = value["runtime"]
    for field in _STARTUP_RUNTIME_SCOPE_FIELDS:
        if runtime[field] != getattr(expected_scope, field):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_CROSS_BINDING_MISMATCH")


def _validate_startup_application_identity(app: dict[str, object]) -> None:
    if not _is_git_hex_digest(app["commit"]) or not _is_git_hex_digest(app["tree"]):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_APPLICATION_IDENTITY_INVALID")
    digests = app["implementation_digests"]
    if type(digests) is not dict or not _REQUIRED_BUILD_IMPLEMENTATIONS.issubset(digests):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_APPLICATION_IDENTITY_INVALID")
    for locator, digest in digests.items():
        if not _is_allowed_implementation_locator(locator) or not _is_hex_digest(digest):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_IMPLEMENTATION_IDENTITY_INVALID")


def load_ordinary_v2_build_startup_config(raw: bytes, *, expected_config_sha256: str) -> OrdinaryV2BuildStartupConfig:
    """Validate bounded canonical startup bytes against a separately supplied digest pin."""
    actual_sha256, value = _parse_startup_config_raw(raw, expected_config_sha256)
    rights_trust = _validate_startup_structure(value)
    _validate_startup_section_fields(value, rights_trust)
    _validate_startup_expectation_lists(value["expected_authority"])
    try:
        from .source_authority.contracts import _scope_from_dict
        expected_scope = _scope_from_dict("ORDINARY_V2_BUILD", value["expected_authority"])
    except (TypeError, ValueError, KeyError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTED_AUTHORITY_INVALID") from exc
    _validate_startup_cross_bindings(value, expected_scope)
    from .ordinary_v2_build_authority import _RESERVATION_ROOT
    if value["output"]["reservation_root"] != str(_RESERVATION_ROOT):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_RESERVATION_ROOT_MISMATCH")
    _validate_startup_application_identity(value["application"])
    return OrdinaryV2BuildStartupConfig(raw, actual_sha256, _freeze_startup_value(value), _STARTUP_CONFIG_SEAL)


def load_ordinary_v2_build_startup_config_file(
    path: Path, *, expected_config_sha256: str,
) -> OrdinaryV2BuildStartupConfig:
    raw = _read_pinned_build_file(path, expected_sha256=expected_config_sha256, max_bytes=1024 * 1024)
    return load_ordinary_v2_build_startup_config(raw, expected_config_sha256=expected_config_sha256)


def _reconstruct_ordinary_v2_build_authority_from_startup(
    config: OrdinaryV2BuildStartupConfig, *, now_utc: datetime, operation_deadline: float,
) -> tuple[object, object]:
    """Rebuild BUILD authority while clipping native verification to its deadline."""
    from . import local_v2_authority

    with local_v2_authority._ordinary_v2_build_helper_budget(operation_deadline):
        return _reconstruct_ordinary_v2_build_authority_with_budget(config, now_utc=now_utc)


def _load_startup_trust_snapshot(trust_cfg: MappingProxyType, *, purpose: str, now_utc: datetime) -> object:
    from . import local_v2_authority

    config_raw = _read_pinned_build_file(
        Path(trust_cfg["config_path"]), expected_sha256=trust_cfg["config_sha256"], max_bytes=1024 * 1024,
    )
    status_raw = _read_pinned_build_file(
        Path(trust_cfg["status_path"]), expected_sha256=trust_cfg["status_sha256"], max_bytes=1024 * 1024,
    )
    return local_v2_authority.load_local_v2_trust_snapshot(
        config_raw, status_raw,
        expected_config_sha256=trust_cfg["config_sha256"],
        expected_status_sha256=trust_cfg["status_sha256"],
        expected_issuer_ref=trust_cfg["issuer_id"],
        expected_fingerprint=trust_cfg["fingerprint"],
        expected_purpose=purpose, now_utc=now_utc,
    )


def _verify_owner_manifest_binding(
    owner_record: MappingProxyType, rights: object, expected_build_scope: object,
) -> None:
    owner_raw = _read_pinned_build_file(
        Path(owner_record["path"]), expected_sha256=owner_record["sha256"], max_bytes=4 * 1024 * 1024,
    )
    owner = _parse_canonical_mapping(owner_raw, max_bytes=4 * 1024 * 1024, label="BUILD_OWNER_MANIFEST")
    rights_scope = rights.payload.scope
    owner_refs_ok = (
        rights_scope.owner_manifest_sha256 == owner_record["sha256"]
        and rights_scope.authorization_ref == owner_record["authorization_ref"]
    )
    source_key = (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
    expected_key = (
        expected_build_scope.source_id, expected_build_scope.source_revision, expected_build_scope.source_sha256,
    )
    if not owner_refs_ok or owner.get("authorization_ref") != owner_record["authorization_ref"]:
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_OWNER_BINDING_MISMATCH")
    if source_key != expected_key:
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_OWNER_BINDING_MISMATCH")


def _reconstruct_ordinary_v2_build_authority_with_budget(
    config: OrdinaryV2BuildStartupConfig, *, now_utc: datetime,
) -> tuple[object, object]:
    """Rebuild source-rights and BUILD proofs from pinned files inside the worker.

    TEST_ONLY proof chains are intentionally rejected here, before any production
    reservation or constructor boundary can be reached.
    """
    if type(config) is not OrdinaryV2BuildStartupConfig or config._seal is not _STARTUP_CONFIG_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_NOT_VERIFIER_ISSUED")
    value = config.value
    try:
        from . import ordinary_v2_admission
        from .ordinary_v2_build_authority import (
            verify_ordinary_v2_build_release, require_production_ordinary_v2_build_release,
        )
        from .source_authority.contracts import ExpectedGrantScope, _scope_from_dict, parse_envelope

        rights_cfg = value["source_rights"]["trust"]
        rights_trust = _load_startup_trust_snapshot(
            rights_cfg, purpose="ORDINARY_V2_SOURCE_RIGHTS", now_utc=now_utc,
        )
        rights_raw = _read_pinned_build_file(
            Path(value["source_rights"]["path"]), expected_sha256=value["source_rights"]["sha256"],
            max_bytes=4 * 1024 * 1024,
        )
        rights_payload = parse_envelope(rights_raw).payload
        rights_expected = ExpectedGrantScope(
            rights_payload.purpose, rights_payload.operations, rights_payload.artifact_types,
            rights_payload.retention_scope, rights_payload.scope,
        )
        rights = ordinary_v2_admission.verify_ordinary_v2_source_rights(
            rights_raw, expected_sha256=value["source_rights"]["sha256"],
            expected_trust_config_sha256=rights_cfg["config_sha256"],
            expected_status_sha256=rights_cfg["status_sha256"], expected_scope=rights_expected,
            trust=rights_trust, now_utc=now_utc,
        )
        build_trust = _load_startup_trust_snapshot(
            value["build_trust"], purpose="ORDINARY_V2_BUILD", now_utc=now_utc,
        )
        release_raw = _read_pinned_build_file(
            Path(value["build_release"]["path"]), expected_sha256=value["build_release"]["sha256"],
            max_bytes=4 * 1024 * 1024,
        )
        scope = json.loads(canonical_bytes(config.expected_authority))
        expected_build_scope = _scope_from_dict("ORDINARY_V2_BUILD", dict(scope))
        build_expected = ExpectedGrantScope(
            "ORDINARY_V2_BUILD", ("ORDINARY_V2_BUILD",), ("ordinary_v2_build_release",),
            "LOCAL_INDEX_ONLY", expected_build_scope,
        )
        release = verify_ordinary_v2_build_release(
            release_raw, expected_sha256=value["build_release"]["sha256"],
            expected_scope=build_expected, trust=build_trust, source_rights=rights, now_utc=now_utc,
        )
    except OrdinaryV2BuildDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_CHILD_AUTHORITY_RECONSTRUCTION_FAILED") from exc
    if rights.test_only or build_trust.test_only:
        raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")
    if release.test_only:
        raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")
    try:
        require_production_ordinary_v2_build_release(release)
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED") from exc
    if rights.envelope_sha256 != expected_build_scope.source_rights_grant_sha256:
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_SCOPE_MISMATCH")
    _verify_owner_manifest_binding(value["owner_manifest"], rights, expected_build_scope)
    return rights, release


def _reconstruct_qualified_direct_identity(
    config: OrdinaryV2BuildStartupConfig, scope: object, technical: object,
) -> tuple[dict[str, object], object, tuple[object, ...]]:
    from .eg2_candidate_identity import EG2CandidatePrecallBinding
    from .eg2_model_loader import _build_direct_modality_eg2_profiles
    from .local_semantic import DirectModalityEG2Identity

    value = config.value
    qualification = value["qualification"]
    _verify_pinned_qualification_receipt(config, technical)
    preflight_raw = _read_pinned_build_file(
        Path(qualification["preflight_path"]), expected_sha256=qualification["preflight_sha256"],
        max_bytes=8 * 1024 * 1024,
    )
    preflight = _parse_canonical_mapping(preflight_raw, max_bytes=8 * 1024 * 1024, label="BUILD_PREFLIGHT")
    live_identity = preflight.get("live_identity")
    prompt = live_identity.get("prompt_identity") if type(live_identity) is dict else None
    historical_binding_raw = _read_pinned_build_file(
        Path(qualification["binding_path"]), expected_sha256=qualification["binding_file_sha256"],
        max_bytes=1024 * 1024,
    )
    historical_binding = EG2CandidatePrecallBinding.from_json(historical_binding_raw)
    if (historical_binding.sha256 != qualification["binding_sha256"]
            or historical_binding.sha256 != technical.candidate_binding_sha256):
        raise OrdinaryV2BuildDenied("BUILD_HISTORICAL_BINDING_IDENTITY_MISMATCH")
    record = historical_binding.canonical_record()
    if type(prompt) is not dict:
        raise OrdinaryV2BuildDenied("BUILD_DIRECT_MODALITY_PROMPT_INVALID")
    try:
        direct_identity = DirectModalityEG2Identity(
            representation_id=record["point_profile_id"], representation_version=2,
            model_revision=record["model_revision"], model_inventory_sha256=record["model_inventory_sha256"],
            weights_sha256=record["weights_sha256"], processor_identity="EmbeddingGemma2Processor",
            processor_digest=record["processor_digest"],
            tokenizer_inventory_sha256=record["tokenizer_inventory_sha256"],
            effective_modality_config_sha256=record["effective_modality_config_sha256"],
            runtime_lock_sha256=record["runtime_lock_sha256"], runtime_identity=record["runtime_identity"],
            package_set_sha256=record["package_set_sha256"],
            lexical_interpreter_sha256=record["lexical_interpreter_sha256"],
            encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
            encoder_implementation_sha256=record["source_implementation_digests"]["model_loader"],
            prompt_name=prompt["name"], prompt_task=prompt["task"], prompt_text=prompt["text"],
            route_contract_id="vip07-eg2-direct-modality-route-v2",
            preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2",
            capability_kind="POINT",
        )
        profiles = _build_direct_modality_eg2_profiles(direct_identity)
    except (KeyError, TypeError, ValueError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_DIRECT_MODALITY_IDENTITY_RECONSTRUCTION_FAILED") from exc
    expected_fingerprints = (scope.point_profile_fingerprint, scope.video_profile_fingerprint)
    rebuilt_fingerprints = tuple(profile.profile_fingerprint for profile in profiles)
    technical_fingerprints = (
        technical.profiles[0].profile_fingerprint, technical.profiles[1].profile_fingerprint,
    )
    if rebuilt_fingerprints != expected_fingerprints or technical_fingerprints != expected_fingerprints:
        raise OrdinaryV2BuildDenied("BUILD_QUALIFIED_PROFILE_COMMITMENT_MISMATCH")
    if direct_identity.representation_version != 2:
        raise OrdinaryV2BuildDenied("BUILD_PRODUCTION_REPRESENTATION_INVALID")
    runtime = value["runtime"]
    if any(runtime[name] != getattr(scope, name) for name in _STARTUP_RUNTIME_SCOPE_FIELDS):
        raise OrdinaryV2BuildDenied("BUILD_QUALIFIED_RUNTIME_COMMITMENT_MISMATCH")
    return record, direct_identity, profiles


def _verify_current_application_identity(
    application: MappingProxyType, scope: object, repository_root: Path, operation_deadline: float,
) -> None:
    if application["commit"] != scope.application_commit or application["tree"] != scope.application_tree:
        raise OrdinaryV2BuildDenied("BUILD_APPLICATION_EXPECTATION_MISMATCH")
    if application["implementation_digests"] != dict(scope.implementation_digests):
        raise OrdinaryV2BuildDenied("BUILD_APPLICATION_EXPECTATION_MISMATCH")
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=repository_root, capture_output=True, check=True,
            timeout=_remaining_build_helper_timeout(operation_deadline),
        ).stdout.decode("ascii").strip()
        tree = subprocess.run(
            ["git", "rev-parse", "HEAD^{tree}"], cwd=repository_root, capture_output=True, check=True,
            timeout=_remaining_build_helper_timeout(operation_deadline),
        ).stdout.decode("ascii").strip()
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_CURRENT_APPLICATION_IDENTITY_UNAVAILABLE") from exc
    if head != application["commit"] or tree != application["tree"]:
        raise OrdinaryV2BuildDenied("BUILD_CURRENT_APPLICATION_COMMIT_OR_TREE_MISMATCH")
    for locator, expected_sha256 in application["implementation_digests"].items():
        implementation_raw = _read_pinned_build_file(
            repository_root / locator, expected_sha256=expected_sha256, max_bytes=16 * 1024 * 1024,
        )
        _verify_build_implementation_git_blob(
            commit=application["commit"], repository_root=repository_root,
            locator=locator, implementation_raw=implementation_raw, operation_deadline=operation_deadline,
        )
    _require_build_implementation_identities(application["implementation_digests"])


def _reconstruct_and_verify_prepared_workload(
    value: MappingProxyType, scope: object, rights: object, video_profile: object,
) -> tuple[OrdinaryV2PreparedWorkload, tuple[object, ...], object]:
    from persistent_local_index.video_persistence import build_video_identity

    workload_record = value["prepared_workload"]
    workload_raw = _read_pinned_build_file(
        Path(workload_record["path"]), expected_sha256=workload_record["sha256"], max_bytes=8 * 1024 * 1024,
    )
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=scope.workload_sha256,
        expected_pts_timebase_evidence_sha256=scope.pts_timebase_evidence_sha256,
    )
    manifest = workload.manifest
    source = manifest["source_identity"]
    fps = tuple(row["window_fingerprint"] for row in manifest["windows"])
    frame_ids = tuple(frame["frame_id"] for row in manifest["windows"] for frame in row["frames"])
    source_key = (source["source_id"], source["source_revision_id"], source["source_sha256"])
    expected_source = (scope.source_id, scope.source_revision, scope.source_sha256)
    if source_key != expected_source or fps != scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("BUILD_PREPARED_WORKLOAD_SCOPE_MISMATCH")
    if frame_ids != scope.prepared_frame_ids or workload.sha256 != scope.workload_sha256:
        raise OrdinaryV2BuildDenied("BUILD_PREPARED_WORKLOAD_SCOPE_MISMATCH")
    if workload.pts_timebase_evidence_sha256 != scope.pts_timebase_evidence_sha256:
        raise OrdinaryV2BuildDenied("BUILD_PREPARED_WORKLOAD_SCOPE_MISMATCH")
    _require_workload_authorization_refs(manifest, rights.payload.scope.authorization_ref)
    windows = reconstruct_ordinary_v2_prepared_windows(
        workload, artifact_root=Path(workload_record["artifact_root"]),
    )
    identity = build_video_identity(workload.video_build_spec)
    _require_video_spec_profile_matches(workload.video_build_spec, video_profile)
    expected_ids = (scope.generation_id, scope.revision_id)
    actual_ids = (identity.video_generation_id, identity.video_revision_id)
    coverage_fps = tuple(row["window_fingerprint"] for row in identity.expected_coverage)
    if actual_ids != expected_ids or coverage_fps != scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("BUILD_PERSISTENCE_IDENTITY_OR_NAMESPACE_MISMATCH")
    expected_namespace = f"{scope.generation_id}/{scope.revision_id}"
    if str(Path(value["output"]["index_root"])) != scope.output_root or value["output"]["namespace"] != expected_namespace:
        raise OrdinaryV2BuildDenied("BUILD_PERSISTENCE_IDENTITY_OR_NAMESPACE_MISMATCH")
    return workload, windows, identity


def _reconstruct_ordinary_v2_build_inputs(
    config: OrdinaryV2BuildStartupConfig, *, now_utc: datetime, operation_deadline: float,
):
    """Verify qualification/application identity and reconstruct only pinned prepared inputs."""
    from .pilot_runtime import verify_qualified_technical_identity

    value = config.value
    rights, release = _reconstruct_ordinary_v2_build_authority_from_startup(
        config, now_utc=now_utc, operation_deadline=operation_deadline,
    )
    scope = release.payload.scope
    qualification = value["qualification"]
    # Verify the legacy technical qualification with its existing read-only verifier.
    technical = verify_qualified_technical_identity(
        preflight_path=qualification["preflight_path"],
        expected_preflight_sha256=qualification["preflight_sha256"],
        receipt_path=qualification["receipt_path"], binding_path=qualification["binding_path"],
    )
    record, direct_identity, profiles = _reconstruct_qualified_direct_identity(config, scope, technical)
    repository_root = Path(__file__).resolve().parents[2]
    _verify_current_application_identity(value["application"], scope, repository_root, operation_deadline)
    _verify_current_build_runtime_identity(record, direct_identity, repository_root)
    _verify_build_model_inventory(value["runtime"]["model_root"], scope.model_inventory_sha256)
    workload, windows, identity = _reconstruct_and_verify_prepared_workload(value, scope, rights, profiles[1])
    return rights, release, technical, direct_identity, profiles, workload, windows, identity


def _verify_current_build_runtime_identity(record: MappingProxyType | dict, identity: object, repository_root: Path) -> None:
    """Re-observe the qualified interpreter, installed package set and lock without loading weights."""
    import importlib.metadata
    import platform

    try:
        runtime_config = json.loads((repository_root / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json").read_text())
        runtime = runtime_config["runtime"]
        executable = Path(sys.executable).absolute()
        interpreter_sha = hashlib.sha256(executable.read_bytes()).hexdigest()
        packages = {}
        for distribution in importlib.metadata.distributions():
            name = distribution.metadata.get("Name")
            if name:
                packages[name.lower().replace("_", "-")] = distribution.version
        package_sha = hashlib.sha256(json.dumps(
            packages, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        ).encode()).hexdigest()
        lock_sha = hashlib.sha256((repository_root / runtime["lock_path"]).read_bytes()).hexdigest()
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_CURRENT_RUNTIME_IDENTITY_UNAVAILABLE") from exc
    observed_platform = f"{platform.system().lower()}-{platform.machine().lower()}"
    record_checks = (
        ("lexical_interpreter", str(executable)),
        ("environment_prefix", str(Path(sys.prefix).resolve())),
        ("python_version", sys.version.split()[0]),
        ("platform", observed_platform),
    )
    for field, actual in record_checks:
        if actual != record.get(field):
            raise OrdinaryV2BuildDenied("BUILD_CURRENT_RUNTIME_IDENTITY_MISMATCH")
    identity_checks = (
        ("lexical_interpreter_sha256", interpreter_sha),
        ("runtime_identity", runtime["id"]),
        ("runtime_lock_sha256", runtime["lock_sha256"]),
        ("runtime_lock_sha256", lock_sha),
        ("package_set_sha256", package_sha),
    )
    for attr, actual in identity_checks:
        if actual != getattr(identity, attr):
            raise OrdinaryV2BuildDenied("BUILD_CURRENT_RUNTIME_IDENTITY_MISMATCH")


def _require_build_implementation_identities(implementation_digests: MappingProxyType | dict) -> None:
    if not _REQUIRED_BUILD_IMPLEMENTATIONS.issubset(implementation_digests):
        raise OrdinaryV2BuildDenied("BUILD_REQUIRED_IMPLEMENTATION_IDENTITY_MISSING")


def _verify_build_model_inventory(model_root: str | Path, expected_sha256: str) -> None:
    from .eg2_model_loader import verify_eg2_artifact_inventory

    try:
        inventory = verify_eg2_artifact_inventory(model_root)
        observed_sha256 = hashlib.sha256(json.dumps(
            inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        ).encode("utf-8")).hexdigest()
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_MODEL_INVENTORY_UNAVAILABLE") from exc
    if observed_sha256 != expected_sha256:
        raise OrdinaryV2BuildDenied("BUILD_MODEL_INVENTORY_COMMITMENT_MISMATCH")


def _require_workload_authorization_refs(manifest: MappingProxyType | dict, authorized_ref: str) -> None:
    refs = {item["authorization_ref"] for item in manifest["declared_inventory"]}
    refs.update(
        item["authorization_ref"]
        for coverage in manifest["video_build_spec"]["expected_coverage"]
        for item in coverage["occurrence_bindings"]
    )
    if refs != {authorized_ref}:
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_OCCURRENCE_AUTHORIZATION_MISMATCH")


def _require_video_spec_profile_matches(spec: object, video_profile: object) -> None:
    expected_space = {
        "schema_id": "vip07.video-space.v1", "model_identity": video_profile.model_identity,
        "processor_identity": video_profile.processor_identity, "representation_kind": "VIDEO_WINDOW",
        "encoder_contract_id": video_profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "dimension": video_profile.dimension, "dtype": video_profile.dtype,
        "normalization_tolerance": float(video_profile.normalization_tolerance),
    }
    expected_policy = {
        "schema_id": "vip07.video-policy.v1", "window_construction_id": video_profile.window_construction_id,
        "sampling_policy_id": video_profile.sampling_policy_id,
        "sampling_policy_version": video_profile.sampling_policy_version,
        "preprocessing_id": video_profile.preprocessing_id,
        "stream_selection_policy_id": video_profile.stream_selection_policy_id,
        "source_time_policy_id": video_profile.source_time_policy_id,
    }
    if dict(spec.space) != expected_space or dict(spec.policy) != expected_policy:
        raise OrdinaryV2BuildDenied("BUILD_PERSISTENCE_PROFILE_RECONCILIATION_FAILED")
    if spec.runtime_identity != video_profile.profile_fingerprint or spec.qualification_mode != "REAL_EG2":
        raise OrdinaryV2BuildDenied("BUILD_PERSISTENCE_PROFILE_RECONCILIATION_FAILED")


def _remaining_build_helper_timeout(operation_deadline: float | None) -> float:
    remaining = 5.0 if operation_deadline is None else min(5.0, operation_deadline - time.monotonic())
    if remaining <= 0:
        raise OrdinaryV2BuildDenied("BUILD_VERIFICATION_BUDGET_EXHAUSTED")
    return remaining


def _verify_build_implementation_git_blob(*, commit: str, repository_root: Path,
                                          locator: str, implementation_raw: bytes,
                                          operation_deadline: float | None = None) -> None:
    """Bind each acceptance-bearing current file to the already pinned Git tree."""
    try:
        pinned = subprocess.run(
            ["git", "rev-parse", f"{commit}:{locator}"], cwd=repository_root,
            capture_output=True, check=True, timeout=_remaining_build_helper_timeout(operation_deadline),
        ).stdout.decode("ascii").strip()
        observed = subprocess.run(
            ["git", "hash-object", "--stdin"], cwd=repository_root, input=implementation_raw,
            capture_output=True, check=True, timeout=_remaining_build_helper_timeout(operation_deadline),
        ).stdout.decode("ascii").strip()
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_IMPLEMENTATION_TREE_IDENTITY_UNAVAILABLE") from exc
    if not pinned or observed != pinned:
        raise OrdinaryV2BuildDenied("BUILD_IMPLEMENTATION_TREE_IDENTITY_MISMATCH")


def _parse_canonical_mapping(raw: bytes, *, max_bytes: int, label: str) -> dict[str, object]:
    if type(raw) is not bytes or not raw:
        raise OrdinaryV2BuildDenied(f"{label}_SIZE_INVALID")
    if len(raw) > max_bytes:
        raise OrdinaryV2BuildDenied(f"{label}_SIZE_INVALID")

    def reject_nonfinite(_token: str) -> None:
        raise OrdinaryV2BuildDenied(f"{label}_NONFINITE_NUMBER")

    try:
        value = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_startup_json_object,
            parse_constant=reject_nonfinite,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OrdinaryV2BuildDenied(f"{label}_JSON_INVALID") from exc
    if type(value) is not dict or canonical_bytes(value) != raw:
        raise OrdinaryV2BuildDenied(f"{label}_NONCANONICAL")
    return value


def ordinary_v2_pts_timebase_sha256(manifest: object) -> str:
    """Digest the closed source/window/frame identity and source-native coordinate projection."""
    if type(manifest) is not dict or type(manifest.get("source_identity")) is not dict:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_PROJECTION_INVALID")
    projection = {
        "schema_id": "vip07.ordinary-v2-pts-timebase-projection.v1",
        "source_identity": {
            key: manifest["source_identity"].get(key)
            for key in ("source_id", "source_revision_id", "source_sha256")
        },
        "windows": [],
    }
    windows = manifest.get("windows")
    if type(windows) is not list:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_PROJECTION_INVALID")
    for row in windows:
        if type(row) is not dict or type(row.get("window")) is not dict:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_PROJECTION_INVALID")
        if type(row.get("frames")) is not list:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_PROJECTION_INVALID")
        coordinates = {name: row["window"].get(name) for name in (
            "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
            "construction_id", "sampling_policy_id", "sampling_policy_version",
        )}
        projection["windows"].append({
            "window_fingerprint": row.get("window_fingerprint"), "coordinates": coordinates,
            "frames": [{name: frame.get(name) for name in ("frame_id", "pts", "decoded_input_sha256")}
                       if type(frame) is dict else frame for frame in row["frames"]],
        })
    return hashlib.sha256(_PREPARED_WORKLOAD_DOMAIN + canonical_bytes(projection)).hexdigest()


def _validate_prepared_source_identity(source: object) -> dict[str, object]:
    if type(source) is not dict or set(source) != _PREPARED_SOURCE_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")
    if not _is_nonempty_str(source["source_id"]) or not _is_nonempty_str(source["source_revision_id"]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")
    if not _is_hex_digest(source["source_sha256"]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")
    return source


def _validate_prepared_inventory_rows(inventory: list[object], source: dict[str, object]) -> None:
    for row in inventory:
        if type(row) is not dict or set(row) != _PREPARED_INVENTORY_FIELDS:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_INVALID")
        if type(row["inventory_ordinal"]) is not int or row["inventory_ordinal"] < 0:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_INVALID")
        if row["source_revision_id"] != source["source_revision_id"] or row["source_sha256"] != source["source_sha256"]:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_INVALID")
    if len({row["occurrence_id"] for row in inventory}) != len(inventory):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_DUPLICATE")


def _validate_prepared_spec_and_inventory(
    value: dict[str, object], source: dict[str, object],
) -> tuple[dict[str, object], list[object], list[object], list[object]]:
    spec_value = value["video_build_spec"]
    if type(spec_value) is not dict or set(spec_value) != _PREPARED_SPEC_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SPEC_FIELDS_INVALID")
    space, policy = spec_value["space"], spec_value["policy"]
    if type(space) is not dict or set(space) != _PREPARED_SPACE_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SPEC_FIELDS_INVALID")
    if type(policy) is not dict or set(policy) != _PREPARED_POLICY_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SPEC_FIELDS_INVALID")
    inventory = value["declared_inventory"]
    occurrence_bindings = value["occurrence_bindings"]
    coverage = spec_value["expected_coverage"]
    windows = value["windows"]
    for seq in (inventory, occurrence_bindings, coverage, windows):
        if type(seq) is not list or not seq:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_OR_COVERAGE_INVALID")
    if len(windows) != len(coverage):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_OR_COVERAGE_INVALID")
    if inventory != spec_value["declared_inventory"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_MISMATCH")
    _validate_prepared_inventory_rows(inventory, source)
    return spec_value, occurrence_bindings, coverage, windows


def _validate_prepared_frame_bounds(frame: dict[str, object]) -> None:
    if frame["media_type"] not in {"image/png", "image/jpeg"}:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")
    width, height, byte_length = frame["width"], frame["height"], frame["byte_length"]
    if type(width) is not int or not 1 <= width <= 8192:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")
    if type(height) is not int or not 1 <= height <= 8192:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")
    if width * height > 32_000_000:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")
    if type(byte_length) is not int or not 1 <= byte_length <= 20 * 1024 * 1024:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")


def _validate_prepared_frame(
    frame: object, window: dict[str, object], prior_pts: int | None,
) -> tuple[object, int, str]:
    from .eg2_runtime import OrderedVideoFrame

    if type(frame) is not dict or set(frame) != _PREPARED_FRAME_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
    pts = frame["pts"]
    if not _is_nonempty_str(frame["frame_id"]) or type(pts) is not int:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
    if pts < 0 or not window["start_pts"] <= pts < window["end_pts_exclusive"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
    if prior_pts is not None and pts <= prior_pts:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
    if not _is_safe_relative_locator(frame["artifact_locator"]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_LOCATOR_INVALID")
    if not _is_hex_digest(frame["artifact_sha256"]) or not _is_hex_digest(frame["decoded_input_sha256"]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DIGEST_INVALID")
    if frame["decoded_input_sha256"] != frame["artifact_sha256"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_IDENTITY_MISMATCH")
    _validate_prepared_frame_bounds(frame)
    built_frame = OrderedVideoFrame(frame["frame_id"], pts, frame["decoded_input_sha256"], None)
    return built_frame, pts, frame["frame_id"]


def _validate_prepared_window_header(
    ordinal: int, expected: object, row: object,
) -> tuple[dict[str, object], list[object]]:
    if type(expected) is not dict or set(expected) != _PREPARED_COVERAGE_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FIELDS_INVALID")
    if type(row) is not dict or set(row) != _PREPARED_WINDOW_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FIELDS_INVALID")
    window = row["window"]
    if type(window) is not dict or set(window) != _PREPARED_WINDOW_ID_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_IDENTITY_INVALID")
    if expected["expected_ordinal"] != ordinal:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_ORDER_OR_COVERAGE_MISMATCH")
    if any(window[name] != expected[name] for name in _PREPARED_WINDOW_ID_FIELDS):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_ORDER_OR_COVERAGE_MISMATCH")
    frames = row["frames"]
    if type(frames) is not list or not frames:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAMES_INVALID")
    return window, frames


def _validate_prepared_window_bindings(bindings: object) -> list[dict[str, object]]:
    if type(bindings) is not list or not bindings:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_INVALID")
    for binding in bindings:
        if type(binding) is not dict or set(binding) != _PREPARED_BINDING_FIELDS:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_INVALID")
    return list(bindings)


def _validate_prepared_window_entry(
    ordinal: int, expected: object, row: object, source_sha256: str,
) -> tuple[list[dict[str, object]], list[str]]:
    from .eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

    window, frames = _validate_prepared_window_header(ordinal, expected, row)
    built_frames = []
    window_frame_ids: list[str] = []
    prior_pts: int | None = None
    for frame in frames:
        built_frame, prior_pts, frame_id = _validate_prepared_frame(frame, window, prior_pts)
        built_frames.append(built_frame)
        window_frame_ids.append(frame_id)
    if not _is_hex_digest(row["window_fingerprint"]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FINGERPRINT_INVALID")
    built = OrderedVideoWindow(
        source_sha256=window["source_sha256"], stream_index=window["stream_index"],
        start_pts=window["start_pts"], end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
        construction_id=window["construction_id"], sampling_policy_id=window["sampling_policy_id"],
        sampling_policy_version=window["sampling_policy_version"], frames=tuple(built_frames),
    )
    fingerprint = ordered_video_window_fingerprint(built)
    if fingerprint != row["window_fingerprint"] or fingerprint != expected["window_fingerprint"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FINGERPRINT_MISMATCH")
    if expected["source_sha256"] != source_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FINGERPRINT_MISMATCH")
    return _validate_prepared_window_bindings(expected["occurrence_bindings"]), window_frame_ids


def _build_prepared_video_spec(spec_value: dict[str, object], coverage: list[object]) -> object:
    try:
        from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

        build_spec = VideoBuildSpec(
            space=spec_value["space"], policy=spec_value["policy"], runtime_identity=spec_value["runtime_identity"],
            declared_inventory=tuple(spec_value["declared_inventory"]), expected_coverage=tuple(coverage),
            revision_id=spec_value["revision_id"], qualification_mode=spec_value["qualification_mode"],
            video_storage_schema_version=spec_value["video_storage_schema_version"],
            processor_receipt_schema_id=spec_value["processor_receipt_schema_id"],
            seal_receipt_schema_id=spec_value["seal_receipt_schema_id"],
            admission_receipt_schema_id=spec_value["admission_receipt_schema_id"],
        )
        build_video_identity(build_spec)
        return build_spec
    except (TypeError, ValueError, KeyError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PERSISTENCE_IDENTITY_INVALID") from exc


def load_ordinary_v2_prepared_workload(
    raw: bytes, *, expected_workload_sha256: str, expected_pts_timebase_evidence_sha256: str,
) -> OrdinaryV2PreparedWorkload:
    """Load a closed ordinary BUILD manifest using two independently pinned commitments."""
    if not _is_hex_digest(expected_workload_sha256) or not _is_hex_digest(expected_pts_timebase_evidence_sha256):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_EXPECTED_DIGEST_INVALID")
    if type(raw) is not bytes or len(raw) > 8 * 1024 * 1024:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SIZE_INVALID")
    workload_sha256 = hashlib.sha256(raw).hexdigest()
    if workload_sha256 != expected_workload_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_DIGEST_MISMATCH")
    value = _parse_canonical_mapping(raw, max_bytes=8 * 1024 * 1024, label="BUILD_WORKLOAD")
    if set(value) != _PREPARED_WORKLOAD_FIELDS or value.get("schema_id") != _PREPARED_WORKLOAD_SCHEMA:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FIELDS_OR_SCHEMA_INVALID")
    source = _validate_prepared_source_identity(value["source_identity"])
    spec_value, occurrence_bindings, coverage, windows = _validate_prepared_spec_and_inventory(value, source)
    flattened_bindings: list[dict[str, object]] = []
    all_frame_ids: list[str] = []
    for ordinal, (expected, row) in enumerate(zip(coverage, windows, strict=True)):
        row_bindings, row_frame_ids = _validate_prepared_window_entry(
            ordinal, expected, row, source["source_sha256"],
        )
        flattened_bindings.extend(row_bindings)
        all_frame_ids.extend(row_frame_ids)
    if occurrence_bindings != flattened_bindings:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_MISMATCH")
    if len(set(all_frame_ids)) != len(all_frame_ids):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DUPLICATE")
    build_spec = _build_prepared_video_spec(spec_value, coverage)
    actual_pts_sha256 = ordinary_v2_pts_timebase_sha256(value)
    if actual_pts_sha256 != expected_pts_timebase_evidence_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_TIMEBASE_COMMITMENT_MISMATCH")
    return OrdinaryV2PreparedWorkload(
        raw, workload_sha256, actual_pts_sha256, _freeze_startup_value(value), build_spec, _PREPARED_WORKLOAD_SEAL,
    )


def _open_absolute_directory_nofollow(path: Path) -> int:
    import errno
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    if not isinstance(path, Path) or not path.is_absolute():
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
    if str(path) != str(Path(path)) or len(path.parts) < 2:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
    if _EMPTY_OR_DOT_PARTS.intersection(path.parts[1:]):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    step_flags = dir_flags | getattr(os, "O_NOFOLLOW", 0)
    directory_fd = -1
    try:
        try:
            directory_fd = os.open(os.sep, dir_flags)
            for part in path.parts[1:]:
                next_fd = os.open(part, step_flags, dir_fd=directory_fd)
                os.close(directory_fd)
                directory_fd = next_fd
        except OSError as exc:
            if directory_fd >= 0:
                os.close(directory_fd)
                directory_fd = -1
            if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
                directory_fd, _ = open_directory_sandbox_fallback_darwin(
                    path.parts, flags=step_flags
                )
            else:
                raise
        if not stat.S_ISDIR(os.fstat(directory_fd).st_mode):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
        opened, directory_fd = directory_fd, -1
        return opened
    finally:
        if directory_fd >= 0:
            os.close(directory_fd)


def _validate_pinned_file_request(path: Path, expected_sha256: str, max_bytes: int) -> None:
    if not isinstance(path, Path) or not path.is_absolute():
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_IDENTITY_INVALID")
    if str(path) != str(Path(path)) or path.name in _EMPTY_OR_DOT_PARTS:
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_IDENTITY_INVALID")
    if type(max_bytes) is not int or max_bytes <= 0:
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_IDENTITY_INVALID")
    if not _is_hex_digest(expected_sha256):
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_IDENTITY_INVALID")


def _read_pinned_build_file(path: Path, *, expected_sha256: str, max_bytes: int) -> bytes:
    _validate_pinned_file_request(path, expected_sha256, max_bytes)
    try:
        parent_fd = _open_absolute_directory_nofollow(path.parent)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_UNAVAILABLE") from exc
    file_fd = -1
    try:
        file_fd = os.open(
            path.name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
            dir_fd=parent_fd,
        )
        before = os.fstat(file_fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_SIZE_INVALID")
        if before.st_size > max_bytes:
            raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_SIZE_INVALID")
        raw = _read_fd_bounded(file_fd, max_bytes)
        after = os.fstat(file_fd)
        if len(raw) > max_bytes or _stat_identity(before) != _stat_identity(after):
            raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_UNSTABLE")
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_DIGEST_MISMATCH")
        return bytes(raw)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_UNAVAILABLE") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        os.close(parent_fd)


def _verify_pinned_qualification_receipt(
    config: OrdinaryV2BuildStartupConfig, technical_identity: object,
) -> None:
    """Bind the historical verifier's receipt bytes to the independent startup digest pin."""
    if type(config) is not OrdinaryV2BuildStartupConfig or config._seal is not _STARTUP_CONFIG_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_QUALIFICATION_STARTUP_IDENTITY_INVALID")
    qualification = config.value["qualification"]
    receipt_raw = _read_pinned_build_file(
        Path(qualification["receipt_path"]), expected_sha256=qualification["receipt_sha256"],
        max_bytes=8 * 1024 * 1024,
    )
    if hashlib.sha256(receipt_raw).hexdigest() != getattr(technical_identity, "receipt_raw_sha256", None):
        raise OrdinaryV2BuildDenied("BUILD_QUALIFICATION_RECEIPT_IDENTITY_MISMATCH")


def _read_prepared_artifact(root_fd: int, locator: str, *, expected_bytes: int, max_bytes: int) -> bytes:
    if not _is_safe_relative_locator(locator):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_LOCATOR_INVALID")
    parts = Path(locator).parts
    current_fd = os.dup(root_fd)
    file_fd = -1
    try:
        for part in parts[:-1]:
            next_fd = os.open(
                part, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=current_fd,
            )
            os.close(current_fd)
            current_fd = next_fd
        file_fd = os.open(parts[-1], os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=current_fd)
        before = os.fstat(file_fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_INVALID")
        if before.st_size != expected_bytes or before.st_size > max_bytes:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_INVALID")
        raw = _read_fd_bounded(file_fd, max_bytes)
        after = os.fstat(file_fd)
        if len(raw) != expected_bytes or len(raw) > max_bytes:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_UNSTABLE")
        if _stat_identity(before) != _stat_identity(after):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_UNSTABLE")
        return bytes(raw)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_UNAVAILABLE") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        os.close(current_fd)


def _decode_prepared_frame(root_fd: int, frame: MappingProxyType) -> object:
    import io
    from PIL import Image
    from .eg2_runtime import OrderedVideoFrame

    raw = _read_prepared_artifact(
        root_fd, frame["artifact_locator"], expected_bytes=frame["byte_length"],
        max_bytes=20 * 1024 * 1024,
    )
    if hashlib.sha256(raw).hexdigest() != frame["artifact_sha256"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_DIGEST_MISMATCH")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            expected_format = {"image/png": "PNG", "image/jpeg": "JPEG"}[frame["media_type"]]
            if image.format != expected_format or image.size != (frame["width"], frame["height"]):
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DECODE_IDENTITY_MISMATCH")
            image.load()
            rgb = image.convert("RGB")
            if rgb.width * rgb.height > 32_000_000:
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DECODE_IDENTITY_MISMATCH")
            payload = rgb.copy()
    except OrdinaryV2BuildDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DECODE_FAILED") from exc
    return OrderedVideoFrame(
        frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], payload,
    )


def reconstruct_ordinary_v2_prepared_windows(
    workload: OrdinaryV2PreparedWorkload, *, artifact_root: Path,
) -> tuple[object, ...]:
    """Verify exact prepared bytes and reconstruct RGB payloads without touching source media."""
    if type(workload) is not OrdinaryV2PreparedWorkload or workload._seal is not _PREPARED_WORKLOAD_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_NOT_VERIFIER_ISSUED")
    try:
        root_fd = _open_absolute_directory_nofollow(artifact_root)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID") from exc
    from .eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

    reconstructed: list[OrderedVideoWindow] = []
    try:
        for row in workload.manifest["windows"]:
            window = row["window"]
            frames = tuple(_decode_prepared_frame(root_fd, frame) for frame in row["frames"])
            reconstructed.append(OrderedVideoWindow(
                source_sha256=window["source_sha256"], stream_index=window["stream_index"],
                start_pts=window["start_pts"], end_pts_exclusive=window["end_pts_exclusive"],
                timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
                construction_id=window["construction_id"], sampling_policy_id=window["sampling_policy_id"],
                sampling_policy_version=window["sampling_policy_version"], frames=frames,
            ))
    finally:
        os.close(root_fd)
    rebuilt_fps = tuple(ordered_video_window_fingerprint(window) for window in reconstructed)
    expected_fps = tuple(row["window_fingerprint"] for row in workload.manifest["windows"])
    if rebuilt_fps != expected_fps:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_RECONSTRUCTED_WINDOW_MISMATCH")
    return tuple(reconstructed)


def prepare_personal_local_video_inputs(
    workload: OrdinaryV2PreparedWorkload, *, expected_workload_sha256: str,
    expected_pts_timebase_evidence_sha256: str, artifact_root: Path,
) -> tuple[object, tuple[object, ...]]:
    """Reuse the verified technical workload and frame reconstruction seams locally.

    This profile-neutral helper carries no Strict release, reservation, proof,
    or admission authority. Callers must provide independent pins for both
    workload commitments on every invocation.
    """
    if type(workload) is not OrdinaryV2PreparedWorkload or workload._seal is not _PREPARED_WORKLOAD_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_NOT_VERIFIER_ISSUED")
    verified = load_ordinary_v2_prepared_workload(
        workload._raw, expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
    )
    windows = reconstruct_ordinary_v2_prepared_windows(verified, artifact_root=artifact_root)
    return verified.video_build_spec, windows


def _validate_evidence_digests_and_text(value: dict[str, object]) -> None:
    for name in _EVIDENCE_DIGESTS:
        if not _is_hex_digest(value[name]):
            raise ValueError(f"ordinary BUILD evidence digest is invalid: {name}")
    for name in _EVIDENCE_TEXT_FIELDS:
        if not _is_nonempty_str(value[name]):
            raise ValueError(f"ordinary BUILD evidence text is invalid: {name}")


def _validate_evidence_counts(value: dict[str, object]) -> None:
    encoded_count = value["encoded_input_count"]
    constructor_count = value["constructor_count"]
    if type(encoded_count) is not int or encoded_count < 0:
        raise ValueError("ordinary BUILD evidence execution counts are invalid")
    if type(constructor_count) is not int or constructor_count < 0:
        raise ValueError("ordinary BUILD evidence execution counts are invalid")
    if value["terminal_disposition"] == "SUCCEEDED" and constructor_count != 1:
        raise ValueError("ordinary BUILD evidence execution counts are invalid")


def _validate_evidence_workload_lists(value: dict[str, object]) -> None:
    fingerprints = value["window_fingerprints"]
    frame_ids = value["prepared_frame_ids"]
    if not isinstance(fingerprints, list) or not fingerprints:
        raise ValueError("ordinary BUILD evidence workload lists are invalid")
    if not isinstance(frame_ids, list) or not frame_ids:
        raise ValueError("ordinary BUILD evidence workload lists are invalid")
    if any(not _is_nonempty_str(item) for item in frame_ids):
        raise ValueError("ordinary BUILD evidence workload lists are invalid")
    if any(not _is_hex_digest(item) for item in fingerprints):
        raise ValueError("ordinary BUILD evidence workload lists are invalid")


def _validate_evidence_implementations(digests: object) -> None:
    if type(digests) is not dict or not digests:
        raise ValueError("ordinary BUILD evidence implementation identity is invalid")
    for path, digest in digests.items():
        if not _is_allowed_implementation_locator(path):
            raise ValueError("ordinary BUILD evidence implementation path is invalid")
        if not _is_hex_digest(digest):
            raise ValueError("ordinary BUILD evidence implementation digest is invalid")


def _validate_evidence_resources(observations: object, ceilings: object) -> None:
    if not isinstance(observations, dict) or set(observations) != _EVIDENCE_RESOURCE_OBSERVATIONS:
        raise ValueError("ordinary BUILD evidence resource observation is invalid")
    for item in observations.values():
        if item is None:
            continue
        if type(item) is not int or item < 0:
            raise ValueError("ordinary BUILD evidence resource observation is invalid")
    if not isinstance(ceilings, dict) or set(ceilings) != _EVIDENCE_RESOURCE_CEILINGS:
        raise ValueError("ordinary BUILD evidence resource ceilings are invalid")
    for item in ceilings.values():
        if type(item) is not int or item <= 0:
            raise ValueError("ordinary BUILD evidence resource ceilings are invalid")


@dataclass(frozen=True)
class OrdinaryV2BuildCompletionEvidence:
    """Closed canonical BUILD completion record, still non-authorizing by itself."""

    _raw: bytes
    _seal: object

    @classmethod
    def from_mapping(cls, value: object) -> "OrdinaryV2BuildCompletionEvidence":
        if not isinstance(value, dict) or set(value) != _EVIDENCE_FIELDS:
            raise ValueError("ordinary BUILD evidence fields are not closed")
        if value["schema_id"] != "vip07.ordinary-v2-build-evidence.v1":
            raise ValueError("unsupported ordinary BUILD evidence schema")
        if value["classification"] not in {"TEST_ONLY_NONQUALIFYING", "OPERATIONAL"}:
            raise ValueError("ordinary BUILD evidence classification is invalid")
        _validate_evidence_digests_and_text(value)
        if value["terminal_disposition"] not in _EVIDENCE_TERMINAL_DISPOSITIONS:
            raise ValueError("ordinary BUILD evidence terminal disposition is invalid")
        _validate_evidence_counts(value)
        _validate_evidence_workload_lists(value)
        _validate_evidence_implementations(value["implementation_digests"])
        _validate_evidence_resources(value["resource_observations"], value["resource_ceilings"])
        if not _is_canonical_absolute_path(value["output_root"]):
            raise ValueError("ordinary BUILD evidence output root is not canonical")
        raw = canonical_bytes(value)
        return cls(raw, _COMPLETION_EVIDENCE_SEAL)

    def __post_init__(self) -> None:
        if self._seal is not _COMPLETION_EVIDENCE_SEAL or type(self._raw) is not bytes:
            raise TypeError("ordinary BUILD completion evidence is not verifier-issued")

    def to_bytes(self) -> bytes:
        return self._raw

    def to_mapping(self) -> MappingProxyType:
        return MappingProxyType(json.loads(self._raw.decode("utf-8")))

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()


_COMPLETION_EVIDENCE_SEAL = object()


def _ordinary_v2_child_process_entry(connection, target, args) -> None:
    """Create a killable process group for the worker and its synchronous helpers."""
    try:
        os.setsid()
        target(connection, *args)
    finally:
        try:
            connection.close()
        except OSError:
            pass


class _OrdinaryV2BuildSupervisor:
    """Bounded spawn/IPC/termination wrapper; child messages remain provisional."""

    _MAX_MESSAGE_BYTES = 64 * 1024
    _TERMINATION_GRACE_SECONDS = 0.5
    _REAP_GRACE_SECONDS = 1.0
    _PROVISIONAL_FIELDS = frozenset({
        "schema_id", "kind", "attempt_id", "generation_id", "revision_id", "completion_evidence_b64",
    })

    @classmethod
    def _run_child_for_test(cls, target, args, *, deadline_seconds: float):
        """Private worker-injection seam for nonqualifying lifecycle tests only."""
        if not callable(target) or type(args) is not tuple:
            raise OrdinaryV2BuildDenied("BUILD_SUPERVISOR_TEST_INPUT_INVALID")
        if type(deadline_seconds) not in (int, float) or not 0.1 <= deadline_seconds <= 300:
            raise OrdinaryV2BuildDenied("BUILD_SUPERVISOR_TEST_INPUT_INVALID")
        return cls._run_child(target, args, deadline_seconds=deadline_seconds)

    @classmethod
    def _await_child_exit(cls, process, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_LATE_RESULT_REFUSED")
        process.join(remaining)
        if process.is_alive():
            raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED")
        if process.exitcode != 0:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_ABNORMAL_EXIT")
        if cls._process_group_alive(process.pid):
            cls._terminate_and_reap(process)
            raise OrdinaryV2BuildDenied("BUILD_CHILD_HELPER_PROCESS_REMAINS")

    @staticmethod
    def _raise_child_rejection(message: dict[str, object]) -> None:
        code = message.get("code")
        if set(message) != {"schema_id", "kind", "code"} or type(code) is not str:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_REJECTION_INVALID")
        if not code.isupper() or not code.replace("_", "").isalnum():
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_REJECTION_INVALID")
        raise OrdinaryV2BuildDenied("BUILD_CHILD_REJECTED:" + code)

    @classmethod
    def _decode_provisional_result(cls, message: dict[str, object]) -> MappingProxyType:
        import base64

        if set(message) != cls._PROVISIONAL_FIELDS:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_FIELDS_INVALID")
        if message.get("kind") != "provisional":
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_RESULT_INVALID")
        for name in ("attempt_id", "generation_id", "revision_id"):
            item = message.get(name)
            if not _is_nonempty_str(item) or len(item) > 128:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_RESULT_INVALID")
        encoded = message.get("completion_evidence_b64")
        if type(encoded) is not str or len(encoded) > 48 * 1024:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_RESULT_OVERSIZED")
        try:
            evidence_raw = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_EVIDENCE_INVALID") from exc
        if base64.b64encode(evidence_raw).decode("ascii") != encoded or len(evidence_raw) > 36 * 1024:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_EVIDENCE_INVALID")
        return MappingProxyType({**message, "completion_evidence_bytes": evidence_raw})

    @classmethod
    def _decode_child_message(cls, raw: bytes | None) -> MappingProxyType:
        if raw is None or not raw:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID")
        if len(raw) > cls._MAX_MESSAGE_BYTES:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID")
        try:
            message = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_startup_json_object)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID") from exc
        if type(message) is not dict or canonical_bytes(message) != raw:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_NONCANONICAL")
        if message.get("schema_id") != "vip07.ordinary-v2-build-child-result.v1":
            raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_FIELDS_INVALID")
        if message.get("kind") == "rejected":
            cls._raise_child_rejection(message)
        return cls._decode_provisional_result(message)

    @classmethod
    def _run_child(cls, target, args, *, deadline_seconds: float):
        deadline = time.monotonic() + deadline_seconds
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe(duplex=False)
        process = context.Process(target=_ordinary_v2_child_process_entry, args=(child, target, args), daemon=False)
        try:
            process.start()
        except BaseException as exc:
            parent.close()
            child.close()
            raise OrdinaryV2BuildDenied("BUILD_CHILD_START_FAILED") from exc
        child.close()
        try:
            try:
                raw = cls._receive_bounded_message(parent, deadline=deadline)
            except TimeoutError as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED") from exc
            except (EOFError, OSError, ValueError) as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID") from exc
            cls._await_child_exit(process, deadline)
            return cls._decode_child_message(raw)
        except BaseException:
            cls._terminate_and_reap(process)
            raise
        finally:
            parent.close()

    @classmethod
    def _receive_bounded_message(cls, connection, *, deadline: float) -> bytes:
        """Read multiprocessing's length-prefixed frame without an unbounded partial read."""
        descriptor = connection.fileno()
        os.set_blocking(descriptor, False)

        def read_exact(length: int) -> bytes:
            result = bytearray()
            while len(result) < length:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("child IPC deadline exceeded")
                ready, _, _ = select.select([descriptor], [], [], remaining)
                if not ready:
                    raise TimeoutError("child IPC deadline exceeded")
                try:
                    chunk = os.read(descriptor, length - len(result))
                except BlockingIOError:
                    continue
                if not chunk:
                    raise EOFError("child closed partial IPC frame")
                result.extend(chunk)
            return bytes(result)

        header = struct.unpack("!i", read_exact(4))[0]
        if header == -1:
            message_size = struct.unpack("!Q", read_exact(8))[0]
        elif header < 0:
            raise ValueError("invalid child IPC frame length")
        else:
            message_size = header
        if message_size > cls._MAX_MESSAGE_BYTES:
            raise ValueError("child IPC frame exceeds the size ceiling")
        return read_exact(message_size)

    @staticmethod
    def _signal_process_group(process, sig: int) -> None:
        try:
            os.killpg(process.pid, sig)
        except OSError:
            if not process.is_alive():
                return
            if sig == signal.SIGKILL and hasattr(process, "kill"):
                process.kill()
            else:
                process.terminate()

    @classmethod
    def _wait_process_group_exit(cls, process, deadline: float) -> None:
        pid = process.pid
        while cls._process_group_alive(pid) and time.monotonic() < deadline:
            process.join(min(0.02, max(0.0, deadline - time.monotonic())))
            time.sleep(0.01)

    @classmethod
    def _terminate_and_reap(cls, process) -> None:
        pid = process.pid
        if pid is None:
            return
        cls._signal_process_group(process, signal.SIGTERM)
        cls._wait_process_group_exit(process, time.monotonic() + cls._TERMINATION_GRACE_SECONDS)
        if cls._process_group_alive(pid):
            cls._signal_process_group(process, signal.SIGKILL)
        reap_deadline = time.monotonic() + cls._REAP_GRACE_SECONDS
        cls._wait_process_group_exit(process, reap_deadline)
        if process.is_alive():
            if hasattr(process, "kill"):
                process.kill()
            else:
                process.terminate()
            process.join(max(0.0, reap_deadline - time.monotonic()))
        if process.is_alive():
            raise OrdinaryV2BuildDenied("BUILD_CHILD_NOT_REAPED")
        if cls._process_group_alive(pid):
            raise OrdinaryV2BuildDenied("BUILD_CHILD_GROUP_NOT_TERMINATED")

    @staticmethod
    def _process_group_alive(pid: int | None) -> bool:
        if pid is None:
            return False
        try:
            os.killpg(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return True
        return True


@dataclass(frozen=True)
class OrdinaryV2BuildReceipt:
    generation_id: str
    revision_id: str
    attempt_id: str
    signed_reservation_id: str
    reservation_record_sha256: str
    workload_sha256: str
    window_fingerprints: tuple[str, ...]
    seal_receipt: dict[str, object]
    build_evidence_sha256: str
    test_only: bool
    admission_state: str = "NOT_ADMITTED"
    semantic_quality: str = "NOT_OBSERVED"


@dataclass(frozen=True)
class _OrdinaryV2BuildWorkerResult:
    """Provisional worker output; only the supervising caller may publish success."""

    receipt: OrdinaryV2BuildReceipt
    completion_evidence: OrdinaryV2BuildCompletionEvidence
    paths: object
    workload_identity: object
    binding: object


@dataclass
class _BuildBudgetTracker:
    started: float
    expected_scope: object
    torch_module: object
    test_fixture: bool
    observed: dict[str, int | None]

    def _sample_mps(self) -> None:
        budget_torch = self.torch_module
        if budget_torch is None:
            import torch as budget_torch
        try:
            mps_bytes = int(budget_torch.mps.driver_allocated_memory())
        except Exception as exc:
            raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_UNAVAILABLE") from exc
        if mps_bytes < 0:
            raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_INVALID")
        prior = self.observed["mps_driver_bytes"] or 0
        self.observed["mps_driver_bytes"] = max(prior, mps_bytes)

    def _sample_temp_bytes(self, paths: object) -> None:
        temp_bytes = 0
        for output in paths.root.rglob("*"):
            info = output.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise OrdinaryV2BuildDenied("BUILD_OUTPUT_SYMLINK_REFUSED")
            if stat.S_ISREG(info.st_mode):
                temp_bytes += info.st_size
        self.observed["temp_bytes"] = max(self.observed["temp_bytes"], temp_bytes)

    def _check_ceilings(self) -> None:
        scope = self.expected_scope
        if self.observed["rss_bytes"] > scope.max_rss_bytes or self.observed["temp_bytes"] > scope.max_temp_bytes:
            raise OrdinaryV2BuildDenied("BUILD_RESOURCE_CEILING_EXCEEDED")
        mps_bytes = self.observed["mps_driver_bytes"]
        if mps_bytes is not None and mps_bytes > scope.max_mps_driver_bytes:
            raise OrdinaryV2BuildDenied("BUILD_RESOURCE_CEILING_EXCEEDED")

    def sample(self, paths: object = None, *, include_mps: bool = True) -> None:
        if time.monotonic() - self.started >= self.expected_scope.max_wall_clock_seconds:
            raise OrdinaryV2BuildDenied("BUILD_DEADLINE_EXCEEDED")
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        rss_bytes = rss if sys.platform == "darwin" else rss * 1024
        self.observed["rss_bytes"] = max(self.observed["rss_bytes"], rss_bytes)
        if include_mps and not self.test_fixture:
            self._sample_mps()
        if paths is not None:
            self._sample_temp_bytes(paths)
        self._check_ceilings()


@dataclass(frozen=True)
class _PreparedBuildContext:
    release: object
    reservation: object
    binding: object
    expected_scope: object
    workload: object
    paths: object
    index_root: Path
    actual_fingerprints: tuple[str, ...]
    frame_ids: tuple[str, ...]
    test_fixture: bool


def _validate_build_revision_authority(
    release: object, reservation: object, expected_scope: object, test_fixture: bool,
) -> None:
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )
    from .source_authority.contracts import OrdinaryV2BuildScope

    if type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")
    if release.test_only is not test_fixture or type(reservation) is not OrdinaryV2BuildReservation:
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")
    if reservation._seal is not _RESERVATION_SEAL or reservation.test_only is not test_fixture:
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")
    if type(expected_scope) is not OrdinaryV2BuildScope or release.payload.scope != expected_scope:
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")


def _validate_build_revision_windows(
    checked_windows: tuple[object, ...], expected_scope: object,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    from .eg2_runtime import ordered_video_window_fingerprint

    actual_fingerprints = tuple(ordered_video_window_fingerprint(window) for window in checked_windows)
    if actual_fingerprints != expected_scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_ORDER_OR_IDENTITY_MISMATCH")
    frame_ids = tuple(frame.frame_id for window in checked_windows for frame in window.frames)
    if frame_ids != expected_scope.prepared_frame_ids:
        raise OrdinaryV2BuildDenied("FIXTURE_PREPARED_FRAME_SET_MISMATCH")
    if len(checked_windows) > expected_scope.max_encoded_inputs or expected_scope.max_model_loads != 1:
        raise OrdinaryV2BuildDenied("FIXTURE_SIGNED_BUDGET_INVALID")
    return actual_fingerprints, frame_ids


def _validate_build_revision_workload(
    video_spec: object, windows: Sequence[object], expected_scope: object, index_root: Path,
) -> tuple[object, object, tuple[object, ...], tuple[str, ...], tuple[str, ...]]:
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, video_revision_paths,
    )
    from .eg2_runtime import OrderedVideoWindow

    if type(video_spec) is not VideoBuildSpec or not isinstance(index_root, Path):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_OR_ROOT_INVALID")
    checked_windows = tuple(windows)
    if not checked_windows or len(checked_windows) != len(expected_scope.window_fingerprints):
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_SET_INVALID")
    if any(type(window) is not OrderedVideoWindow for window in checked_windows):
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_SET_INVALID")
    workload = build_video_identity(video_spec)
    paths = video_revision_paths(index_root, workload.video_generation_id, workload.video_revision_id)
    if str(index_root) != expected_scope.output_root or workload.video_generation_id != expected_scope.generation_id:
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_EXPECTATION_MISMATCH")
    coverage_fps = tuple(item["window_fingerprint"] for item in workload.expected_coverage)
    if workload.video_revision_id != expected_scope.revision_id or coverage_fps != expected_scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_EXPECTATION_MISMATCH")
    actual_fingerprints, frame_ids = _validate_build_revision_windows(checked_windows, expected_scope)
    return workload, paths, checked_windows, actual_fingerprints, frame_ids


def _make_test_fixture_video_encoder(dimension: int):
    import numpy as np
    from .eg2_runtime import ProcessorReceipt, VideoEmbeddingBatch, ordered_video_window_fingerprint

    def fixture_encoder(values):
        submitted = tuple(values)
        vectors = np.zeros((len(submitted), dimension), dtype=np.float32)
        vectors[:, 0] = 1.0
        return VideoEmbeddingBatch(
            vectors,
            tuple(ProcessorReceipt(
                ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
                tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
                "preflight", None, None,
            ) for window in submitted),
        )

    return fixture_encoder


def _revalidate_worker_binding(ctx: _PreparedBuildContext) -> None:
    from .eg2_candidate_identity import (
        _validate_ordinary_v2_build_binding_for_test, validate_ordinary_v2_build_binding,
    )

    validate_binding = (
        _validate_ordinary_v2_build_binding_for_test if ctx.test_fixture else validate_ordinary_v2_build_binding
    )
    validate_binding(
        ctx.binding, expected_digest=ctx.binding.sha256, expected_values=ctx.expected_scope.to_dict(),
        release=ctx.release, reservation=ctx.reservation, now_utc=datetime.now(timezone.utc),
    )


def _encode_and_finalize_windows(
    ctx: _PreparedBuildContext, windows: tuple[object, ...], video_runtime: object, tracker: _BuildBudgetTracker,
) -> tuple[int, dict[str, object]]:
    from persistent_local_index.video_persistence import (
        append_video_window, begin_video_finalization, open_video_revision, resume_video_finalization,
    )

    encoded_input_debits = 0
    with open_video_revision(ctx.paths, ctx.workload, create=True) as store:
        for ordinal, window in enumerate(windows):
            tracker.sample(ctx.paths)
            _revalidate_worker_binding(ctx)
            if encoded_input_debits >= ctx.expected_scope.max_encoded_inputs:
                raise OrdinaryV2BuildDenied("BUILD_ENCODED_INPUT_BUDGET_EXCEEDED")
            # Debit before invocation. A failed encode remains an attempted input.
            encoded_input_debits += 1
            batch = video_runtime.encode_video_windows((window,))
            tracker.sample(ctx.paths)
            _revalidate_worker_binding(ctx)
            if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
                raise OrdinaryV2BuildDenied("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")
            expected = ctx.workload.expected_coverage[ordinal]
            append_video_window(store, window, batch.receipts[0], expected["occurrence_bindings"], batch.vectors[0])
            tracker.sample(ctx.paths)
        tracker.sample(ctx.paths)
        _revalidate_worker_binding(ctx)
        begin_video_finalization(store)
    seal = resume_video_finalization(ctx.paths, ctx.workload)
    tracker.sample(ctx.paths)
    _revalidate_worker_binding(ctx)
    return encoded_input_debits, seal


def _assemble_build_worker_result(
    ctx: _PreparedBuildContext, tracker: _BuildBudgetTracker,
    counts: tuple[int, int], seal: dict[str, object],
) -> _OrdinaryV2BuildWorkerResult:
    encoded_input_debits, constructor_invocations = counts
    inventory = {
        "manifest": hashlib.sha256(ctx.paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(ctx.paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(ctx.paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(ctx.paths.seal_receipt.read_bytes()).hexdigest(),
    }
    output_inventory_sha256 = hashlib.sha256(canonical_bytes(inventory)).hexdigest()
    reservation_raw = Path(ctx.reservation.record_path).read_bytes()
    claim_raw = Path(ctx.reservation.record_path).with_name(
        ctx.reservation.reservation_id + ".constructor-claim.json"
    ).read_bytes()
    tracker.sample(ctx.paths)
    scope = ctx.expected_scope
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping({
        "schema_id": "vip07.ordinary-v2-build-evidence.v1",
        "classification": "TEST_ONLY_NONQUALIFYING" if ctx.test_fixture else "OPERATIONAL",
        "release_sha256": ctx.release.release_sha256,
        "source_rights_sha256": scope.source_rights_grant_sha256,
        "source_rights_trust_config_sha256": ctx.release._source_rights.trust_config_sha256,
        "source_rights_trust_status_sha256": ctx.release._source_rights.status_sha256,
        "source_id": scope.source_id,
        "source_revision": scope.source_revision,
        "build_trust_config_sha256": ctx.release.trust_config_sha256,
        "build_trust_status_sha256": ctx.release.status_sha256,
        "attempt_id": scope.attempt_id,
        "derived_reservation_id": ctx.reservation.reservation_id,
        "signed_reservation_id": scope.reservation_id,
        "reservation_record_sha256": hashlib.sha256(reservation_raw).hexdigest(),
        "constructor_claim_sha256": hashlib.sha256(claim_raw).hexdigest(),
        "precall_binding_sha256": ctx.binding.sha256,
        "workload_sha256": scope.workload_sha256,
        "window_fingerprints": list(ctx.actual_fingerprints),
        "prepared_frame_ids": list(ctx.frame_ids),
        "pts_timebase_evidence_sha256": scope.pts_timebase_evidence_sha256,
        "application_commit": scope.application_commit,
        "application_tree": scope.application_tree,
        "implementation_digests": dict(scope.implementation_digests),
        "model_revision": scope.model_revision,
        "model_inventory_sha256": scope.model_inventory_sha256,
        "weights_sha256": scope.weights_sha256,
        "processor_digest": scope.processor_digest,
        "runtime_lock_sha256": scope.runtime_lock_sha256,
        "package_set_sha256": scope.package_set_sha256,
        "effective_modality_config_sha256": scope.effective_modality_config_sha256,
        "point_profile_fingerprint": scope.point_profile_fingerprint,
        "video_profile_fingerprint": scope.video_profile_fingerprint,
        "encoded_input_count": encoded_input_debits, "constructor_count": constructor_invocations,
        "resource_observations": {**tracker.observed},
        "resource_ceilings": {name: getattr(scope, name) for name in (
            "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
            "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
        )},
        "terminal_disposition": "SUCCEEDED", "output_root": str(ctx.index_root),
        "generation_id": ctx.workload.video_generation_id, "revision_id": ctx.workload.video_revision_id,
        "output_inventory_sha256": output_inventory_sha256,
        "seal_raw_sha256": inventory["seal"],
    })
    receipt = OrdinaryV2BuildReceipt(
        ctx.workload.video_generation_id, ctx.workload.video_revision_id, scope.attempt_id,
        scope.reservation_id, ctx.reservation.record_sha256, scope.workload_sha256,
        ctx.actual_fingerprints, seal, evidence.sha256, ctx.test_fixture,
    )
    return _OrdinaryV2BuildWorkerResult(receipt, evidence, ctx.paths, ctx.workload, ctx.binding)


def _build_prepared_video_revision(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path, test_fixture: bool,
) -> _OrdinaryV2BuildWorkerResult:
    """Shared ordered persistence path; authority classification is fixed by its private caller."""
    from .eg2_candidate_identity import _ordinary_v2_build_test_scope, ordinary_v2_build_loader_scope
    from .eg2_model_loader import load_controlled_local_eg2_runtime
    from .local_semantic import CheckedRealEG2Runtime

    _validate_build_revision_authority(release, reservation, expected_scope, test_fixture)
    workload, paths, checked_windows, actual_fingerprints, frame_ids = _validate_build_revision_workload(
        video_spec, windows, expected_scope, index_root,
    )
    tracker = _BuildBudgetTracker(
        started=time.monotonic(), expected_scope=expected_scope, torch_module=torch_module,
        test_fixture=test_fixture, observed={"rss_bytes": 0, "mps_driver_bytes": None, "temp_bytes": 0},
    )
    constructor_invocations = 0
    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    scope_factory = _ordinary_v2_build_test_scope if test_fixture else ordinary_v2_build_loader_scope

    def before_physical_constructor():
        nonlocal constructor_invocations
        constructor_invocations += 1

    # Validate process-owned limits before entering A4, which owns MPS init.
    tracker.sample(paths, include_mps=False)
    with scope_factory(release, reservation):
        _point_runtime, video_runtime = load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=expected_scope.model_revision,
            weights_sha256=expected_scope.weights_sha256, processor_digest=expected_scope.processor_digest,
            processor_observations_out=processor_observations,
            artifact_inventory_sha256=expected_scope.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=direct_identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_scope.to_dict(), model_entry_observations_out=model_entry_observations,
            _sentence_transformer_cls=sentence_transformer_cls,
            _torch_module=torch_module,
            _offline_override_for_test=test_fixture,
            _before_physical_load=before_physical_constructor,
        )
    tracker.sample()
    if type(video_runtime) is not CheckedRealEG2Runtime or video_runtime.profile.representation_kind != "VIDEO_WINDOW":
        raise OrdinaryV2BuildDenied("FIXTURE_VIDEO_RUNTIME_NOT_CONTROLLED")
    if test_fixture:
        # Keep image payloads synthetic while traversing the genuine shared loader.
        video_runtime = replace(
            video_runtime, video_encoder=_make_test_fixture_video_encoder(video_runtime.profile.dimension),
        )
    ctx = _PreparedBuildContext(
        release=release, reservation=reservation, binding=binding, expected_scope=expected_scope,
        workload=workload, paths=paths, index_root=index_root,
        actual_fingerprints=actual_fingerprints, frame_ids=frame_ids, test_fixture=test_fixture,
    )
    encoded_input_debits, seal = _encode_and_finalize_windows(ctx, checked_windows, video_runtime, tracker)
    return _assemble_build_worker_result(ctx, tracker, (encoded_input_debits, constructor_invocations), seal)


def _publish_supervised_build_success(
    result: _OrdinaryV2BuildWorkerResult, *, expected_scope: object, source_rights: object,
    release: object, reservation: object, binding_sha256: str,
) -> OrdinaryV2BuildReceipt:
    """Inspect worker output before the parent publishes the sole success record."""
    if type(result) is not _OrdinaryV2BuildWorkerResult or type(result.completion_evidence) is not OrdinaryV2BuildCompletionEvidence:
        raise OrdinaryV2BuildDenied("BUILD_WORKER_RESULT_INVALID")
    if result.completion_evidence.sha256 != result.receipt.build_evidence_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKER_RESULT_INVALID")
    if result.completion_evidence.to_mapping()["terminal_disposition"] != "SUCCEEDED":
        raise OrdinaryV2BuildDenied("BUILD_WORKER_RESULT_INVALID")
    from .eg2_candidate_identity import _validate_ordinary_v2_build_binding_for_test

    def validate_final_authority() -> None:
        _validate_ordinary_v2_build_binding_for_test(
            result.binding, expected_digest=binding_sha256,
            expected_values=expected_scope.to_dict(), release=release, reservation=reservation,
            now_utc=datetime.now(timezone.utc),
        )

    _publish_parent_owned_build_completion(
        paths=result.paths, evidence=result.completion_evidence, scope=expected_scope,
        workload_identity=result.workload_identity, source_rights=source_rights,
        release=release, reservation=reservation, binding_sha256=binding_sha256,
        operation_deadline=time.monotonic() + expected_scope.max_wall_clock_seconds,
        authority_expiry=_build_authority_expiry(release, source_rights),
        validate_final_authority=validate_final_authority,
    )
    return result.receipt


def _build_prepared_video_revision_for_test(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path,
) -> OrdinaryV2BuildReceipt:
    """Private nonqualifying test seam; it cannot issue or publish admission."""
    result = _build_prepared_video_revision(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=expected_scope,
        video_spec=video_spec, windows=windows, sentence_transformer_cls=sentence_transformer_cls,
        torch_module=torch_module, index_root=index_root, test_fixture=True,
    )
    return _publish_supervised_build_success(
        result, expected_scope=expected_scope, source_rights=release._source_rights,
        release=release, reservation=reservation, binding_sha256=binding.sha256,
    )


def _ordinary_v2_build_child(connection, startup_raw: bytes, startup_sha256: str, deadline_monotonic: float) -> None:
    """Keep retained trust-helper calls clipped for the full supervised child lifecycle."""
    from . import local_v2_authority

    with local_v2_authority._ordinary_v2_build_helper_budget(deadline_monotonic):
        _ordinary_v2_build_child_with_helper_budget(
            connection, startup_raw, startup_sha256, deadline_monotonic,
        )


def _normalize_child_rejection_code(exc: OrdinaryV2BuildDenied) -> str:
    code = str(exc).split(":", 1)[0]
    if not code or not code.isupper():
        return "BUILD_CHILD_REFUSED"
    if not code.replace("_", "").isalnum():
        return "BUILD_CHILD_REFUSED"
    return code[:128]


def _ordinary_v2_build_child_with_helper_budget(
    connection, startup_raw: bytes, startup_sha256: str, deadline_monotonic: float,
) -> None:
    """Fresh production child: independently verifies, consumes one reservation, and reports provisional evidence."""
    import base64
    from .eg2_candidate_identity import OrdinaryV2BuildPrecallBinding
    from .ordinary_v2_build_authority import reserve_ordinary_v2_build

    def reject(code: str) -> None:
        connection.send_bytes(canonical_bytes({
            "schema_id": "vip07.ordinary-v2-build-child-result.v1", "kind": "rejected", "code": code,
        }))

    try:
        if time.monotonic() >= deadline_monotonic:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED")
        startup = load_ordinary_v2_build_startup_config(
            startup_raw, expected_config_sha256=startup_sha256,
        )
        rights, release, _technical, direct_identity, profiles, workload, windows, _identity = (
            _reconstruct_ordinary_v2_build_inputs(
                startup, now_utc=datetime.now(timezone.utc), operation_deadline=deadline_monotonic,
            )
        )
        if rights.test_only or release.test_only:
            raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")
        if time.monotonic() >= deadline_monotonic:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED")
        reservation = reserve_ordinary_v2_build(release)
        binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
        if time.monotonic() >= deadline_monotonic:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED")
        result = _build_prepared_video_revision(
            model_root=startup.value["runtime"]["model_root"], direct_identity=direct_identity,
            profiles=profiles, release=release, reservation=reservation, binding=binding,
            expected_scope=release.payload.scope, video_spec=workload.video_build_spec, windows=windows,
            sentence_transformer_cls=None, torch_module=None,
            index_root=Path(startup.value["output"]["index_root"]), test_fixture=False,
        )
        if time.monotonic() >= deadline_monotonic:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_LATE_RESULT_REFUSED")
        evidence = result.completion_evidence
        if evidence.to_mapping()["classification"] != "OPERATIONAL":
            raise OrdinaryV2BuildDenied("BUILD_CHILD_TEST_ONLY_RESULT_REFUSED")
        connection.send_bytes(canonical_bytes({
            "schema_id": "vip07.ordinary-v2-build-child-result.v1", "kind": "provisional",
            "attempt_id": release.payload.scope.attempt_id,
            "generation_id": release.payload.scope.generation_id,
            "revision_id": release.payload.scope.revision_id,
            "completion_evidence_b64": base64.b64encode(evidence.to_bytes()).decode("ascii"),
        }))
    except OrdinaryV2BuildDenied as exc:
        reject(_normalize_child_rejection_code(exc))
    except BaseException:
        reject("BUILD_CHILD_FAILED")


def _validated_persisted_reservation(
    *, release: object, evidence: OrdinaryV2BuildCompletionEvidence,
) -> object:
    """Reconstruct a parent-side reservation only from its validated durable record."""
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, _RESERVATION_ROOT, _RESERVATION_SEAL, _reservation_identity,
    )

    record = evidence.to_mapping()
    reservation_id = record["derived_reservation_id"]
    if not _is_hex_digest(reservation_id) or reservation_id != _reservation_identity(release):
        raise OrdinaryV2BuildDenied("BUILD_RESERVATION_ID_INVALID")
    reservation_path = _RESERVATION_ROOT / f"{reservation_id}.json"
    raw = _read_pinned_build_file(
        reservation_path, expected_sha256=record["reservation_record_sha256"], max_bytes=16 * 1024,
    )
    reservation_record = _parse_canonical_mapping(raw, max_bytes=16 * 1024, label="BUILD_RESERVATION")
    scope = release.payload.scope
    expected = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id, "signed_reservation_id": scope.reservation_id,
        "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
        "status_sha256": release.status_sha256, "attempt_id": scope.attempt_id,
        "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
        "reserved_at": reservation_record.get("reserved_at"), "test_only": False,
    }
    raw_sha256 = hashlib.sha256(raw).hexdigest()
    if reservation_record != expected or type(expected["reserved_at"]) is not str:
        raise OrdinaryV2BuildDenied("BUILD_RESERVATION_RECORD_RECONCILIATION_FAILED")
    if record["reservation_record_sha256"] != raw_sha256:
        raise OrdinaryV2BuildDenied("BUILD_RESERVATION_RECORD_RECONCILIATION_FAILED")
    return OrdinaryV2BuildReservation(
        reservation_id, release.release_sha256, scope.attempt_id, expected["reserved_at"], False,
        _RESERVATION_SEAL, str(reservation_path), raw_sha256,
    )


def _validate_operational_completion_evidence(
    evidence: OrdinaryV2BuildCompletionEvidence, *, scope: object,
) -> None:
    """Check that a child observation accounts for exactly the signed BUILD budget."""
    record = evidence.to_mapping()
    observations = record["resource_observations"]
    ceilings = record["resource_ceilings"]
    expected_ceilings = {name: getattr(scope, name) for name in _EVIDENCE_RESOURCE_CEILINGS}
    accounting_pairs = (
        (record["classification"], "OPERATIONAL"),
        (record["terminal_disposition"], "SUCCEEDED"),
        (record["encoded_input_count"], len(scope.window_fingerprints)),
        (record["constructor_count"], 1),
        (record["window_fingerprints"], list(scope.window_fingerprints)),
        (record["prepared_frame_ids"], list(scope.prepared_frame_ids)),
        (ceilings, expected_ceilings),
    )
    for actual, expected in accounting_pairs:
        if actual != expected:
            raise OrdinaryV2BuildDenied("BUILD_COMPLETION_ACCOUNTING_MISMATCH")
    for observation_name, ceiling_name in (
        ("rss_bytes", "max_rss_bytes"), ("mps_driver_bytes", "max_mps_driver_bytes"),
        ("temp_bytes", "max_temp_bytes"),
    ):
        observed = observations[observation_name]
        if type(observed) is not int or observed < 0:
            raise OrdinaryV2BuildDenied("BUILD_COMPLETION_RESOURCE_OBSERVATION_INVALID")
        if observed > ceilings[ceiling_name]:
            raise OrdinaryV2BuildDenied("BUILD_COMPLETION_RESOURCE_OBSERVATION_INVALID")


@contextmanager
def _bounded_build_output_lock(lock_path: Path, *, operation_deadline: float, on_precommit_failure=None):
    """Acquire the existing BUILD output lock without allowing an unbounded wait."""
    try:
        descriptor = os.open(
            lock_path, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
        )
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_OUTPUT_LOCK_UNAVAILABLE") from exc
    acquired = False
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise OrdinaryV2BuildDenied("BUILD_OUTPUT_LOCK_UNSAFE")
        while True:
            if time.monotonic() >= operation_deadline:
                raise OrdinaryV2BuildDenied("BUILD_OUTPUT_LOCK_DEADLINE_EXCEEDED")
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except BlockingIOError:
                time.sleep(min(0.01, max(0.0, operation_deadline - time.monotonic())))
            except OSError as exc:
                raise OrdinaryV2BuildDenied("BUILD_OUTPUT_LOCK_FAILED") from exc
        try:
            yield
        except BaseException:
            if on_precommit_failure is not None:
                on_precommit_failure()
            raise
    finally:
        if acquired:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def _build_authority_expiry(release: object, source_rights: object) -> datetime:
    scope = release.payload.scope
    return min(
        datetime.strptime(release.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc),
        datetime.strptime(source_rights.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc),
        datetime.strptime(scope.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc),
        release._trust_snapshot.valid_until, source_rights._trust_snapshot.valid_until,
    )


@dataclass(frozen=True)
class _PublicationContext:
    paths: object
    evidence: OrdinaryV2BuildCompletionEvidence
    record: MappingProxyType
    scope: object
    workload_identity: object
    source_rights: object
    release: object
    reservation: object
    binding_sha256: str
    operation_deadline: float
    authority_expiry: datetime
    validate_final_authority: object


@dataclass
class _StagingState:
    evidence_path: Path
    pending_path: Path
    fd: int = -1
    staged_info: os.stat_result | None = None
    publication_link_attempted: bool = False
    committed: bool = False


def _inspect_provisional_output(ctx: _PublicationContext) -> None:
    from .ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    observed = inspect_sealed_ordinary_v2_build_output(
        ctx.paths, expected_scope=ctx.scope, independently_pinned_workload=ctx.workload_identity,
        source_rights_proof=ctx.source_rights, now_utc=datetime.now(timezone.utc),
        expected_build_evidence_sha256=ctx.evidence.sha256, build_release=ctx.release,
        reservation=ctx.reservation, binding_sha256=ctx.binding_sha256,
        provisional_build_evidence=ctx.evidence, output_lock_held=True,
    )
    if observed.output_inventory_sha256 != ctx.record["output_inventory_sha256"]:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_OUTPUT_INVENTORY_MISMATCH")


def _stage_completion_evidence(state: _StagingState, payload: bytes) -> None:
    flags = (
        os.O_RDWR | os.O_CREAT | os.O_EXCL
        | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    )
    state.fd = os.open(state.pending_path, flags, 0o600)
    state.staged_info = os.fstat(state.fd)
    with os.fdopen(state.fd, "wb", closefd=False) as output:
        output.write(payload)
        output.flush()
        os.fsync(state.fd)
    if os.fstat(state.fd).st_size != len(payload):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_VERIFY_FAILED")
    os.lseek(state.fd, 0, os.SEEK_SET)
    staged = bytearray()
    while len(staged) < len(payload):
        chunk = os.read(state.fd, min(64 * 1024, len(payload) - len(staged)))
        if not chunk:
            break
        staged.extend(chunk)
    if bytes(staged) != payload:
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_VERIFY_FAILED")
    named_info = state.pending_path.lstat()
    if not _is_same_regular_inode(named_info, state.staged_info):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_CHANGED")


def _rollback_published_evidence_while_locked(state: _StagingState, output_root: Path) -> None:
    if not state.publication_link_attempted or state.committed:
        return
    try:
        try:
            current = state.evidence_path.lstat()
        except FileNotFoundError:
            return
        if not _is_same_regular_inode(current, state.staged_info):
            raise OSError("published completion inode cannot be proven to belong to this attempt")
        state.evidence_path.unlink()
        _fsync_directory_nofollow(output_root)
    except OSError as rollback_exc:
        raise OrdinaryV2BuildDenied("BUILD_PUBLICATION_TERMINAL_UNCERTAIN") from rollback_exc


def _cleanup_pending_evidence(state: _StagingState, parent_dir: Path) -> None:
    if state.fd < 0:
        return
    try:
        if state.committed:
            return
        try:
            current = state.pending_path.lstat()
        except FileNotFoundError:
            return
        if _is_same_regular_inode(current, state.staged_info):
            state.pending_path.unlink()
            _fsync_directory_nofollow(parent_dir)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_PUBLICATION_TERMINAL_UNCERTAIN") from exc
    finally:
        os.close(state.fd)


def _commit_staged_completion(state: _StagingState, ctx: _PublicationContext) -> object:
    from .ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    _revalidate_build_publication_authority(
        ctx.validate_final_authority,
        operation_deadline=ctx.operation_deadline,
        authority_expiry=ctx.authority_expiry,
    )
    state.publication_link_attempted = True
    try:
        os.link(state.pending_path, state.evidence_path, follow_symlinks=False)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_PUBLICATION_REFUSED") from exc
    published_info = state.evidence_path.lstat()
    if not _is_same_regular_inode(published_info, state.staged_info):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_PUBLICATION_VERIFY_FAILED")
    _fsync_directory_nofollow(ctx.paths.root)
    _require_build_publication_window(
        operation_deadline=ctx.operation_deadline, authority_expiry=ctx.authority_expiry,
        now_utc=datetime.now(timezone.utc),
    )
    persisted = inspect_sealed_ordinary_v2_build_output(
        ctx.paths, expected_scope=ctx.scope, independently_pinned_workload=ctx.workload_identity,
        source_rights_proof=ctx.source_rights, now_utc=datetime.now(timezone.utc),
        expected_build_evidence_sha256=ctx.evidence.sha256, build_release=ctx.release,
        reservation=ctx.reservation, binding_sha256=ctx.binding_sha256, output_lock_held=True,
    )
    if persisted.provenance_disposition != "RECONCILED":
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_RECONCILIATION_FAILED")
    _revalidate_build_publication_authority(
        ctx.validate_final_authority,
        operation_deadline=ctx.operation_deadline,
        authority_expiry=ctx.authority_expiry,
    )
    state.pending_path.unlink()
    _fsync_directory_nofollow(ctx.paths.root.parent)
    _revalidate_build_publication_authority(
        ctx.validate_final_authority,
        operation_deadline=ctx.operation_deadline,
        authority_expiry=ctx.authority_expiry,
    )
    state.committed = True
    return persisted


def _publish_parent_owned_build_completion(
    *, paths: object, evidence: OrdinaryV2BuildCompletionEvidence, scope: object,
    workload_identity: object, source_rights: object, release: object, reservation: object,
    binding_sha256: str, operation_deadline: float, authority_expiry: datetime,
    validate_final_authority,
):
    """Shared production/TEST_ONLY parent publication with closed-inventory staging.

    The commit point is after the atomic no-overwrite link is durable and the
    persisted record has passed the independent inspector. Before that point,
    failures attempt to withdraw only this publisher's inode. An unprovable
    rollback raises an uncertain terminal disposition and must not be attested.
    """
    if type(evidence) is not OrdinaryV2BuildCompletionEvidence:
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_CLASSIFICATION_INVALID")
    record = evidence.to_mapping()
    expected_classification = "TEST_ONLY_NONQUALIFYING" if release.test_only else "OPERATIONAL"
    if record["classification"] != expected_classification or record["terminal_disposition"] != "SUCCEEDED":
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_CLASSIFICATION_INVALID")
    ctx = _PublicationContext(
        paths=paths, evidence=evidence, record=record, scope=scope,
        workload_identity=workload_identity, source_rights=source_rights,
        release=release, reservation=reservation, binding_sha256=binding_sha256,
        operation_deadline=operation_deadline, authority_expiry=authority_expiry,
        validate_final_authority=validate_final_authority,
    )
    # Same-filesystem staging beside the revision root leaves the sealed output
    # inventory closed while still allowing an atomic hard-link publication.
    state = _StagingState(
        evidence_path=paths.root / "ordinary-build-evidence.json",
        pending_path=paths.root.parent / (
            f".{paths.root.name}.{reservation.reservation_id}.ordinary-build-evidence.pending"
        ),
    )

    def rollback_completion_while_locked() -> None:
        _rollback_published_evidence_while_locked(state, paths.root)

    try:
        with _bounded_build_output_lock(
            paths.lock, operation_deadline=operation_deadline,
            on_precommit_failure=rollback_completion_while_locked,
        ):
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            _inspect_provisional_output(ctx)
            _stage_completion_evidence(state, evidence.to_bytes())
            # The staging file is outside paths.root; this second complete
            # observation proves that staging has not weakened the closed set.
            _inspect_provisional_output(ctx)
            return _commit_staged_completion(state, ctx)
    finally:
        _cleanup_pending_evidence(state, paths.root.parent)


def _parent_reconcile_and_publish_build(
    *, config: OrdinaryV2BuildStartupConfig, provisional: MappingProxyType,
    operation_deadline: float,
) -> OrdinaryV2BuildReceipt:
    """Keep retained trust-helper calls clipped through reconciliation and publication."""
    from . import local_v2_authority

    with local_v2_authority._ordinary_v2_build_helper_budget(operation_deadline):
        return _parent_reconcile_and_publish_build_with_helper_budget(
            config=config, provisional=provisional, operation_deadline=operation_deadline,
        )


def _parse_provisional_completion_evidence(
    provisional: MappingProxyType,
) -> tuple[OrdinaryV2BuildCompletionEvidence, MappingProxyType]:
    import base64

    try:
        encoded = provisional["completion_evidence_b64"]
        raw = base64.b64decode(encoded, validate=True)
        value = _parse_canonical_mapping(raw, max_bytes=36 * 1024, label="BUILD_CHILD_EVIDENCE")
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(value)
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_CHILD_EVIDENCE_INVALID") from exc
    record = evidence.to_mapping()
    if record["classification"] != "OPERATIONAL" or record["terminal_disposition"] != "SUCCEEDED":
        raise OrdinaryV2BuildDenied("BUILD_CHILD_RESULT_IDENTITY_MISMATCH")
    identity_pairs = (
        (record["attempt_id"], provisional["attempt_id"]),
        (record["generation_id"], provisional["generation_id"]),
        (record["revision_id"], provisional["revision_id"]),
    )
    for actual, expected in identity_pairs:
        if actual != expected:
            raise OrdinaryV2BuildDenied("BUILD_CHILD_RESULT_IDENTITY_MISMATCH")
    return evidence, record


def _verify_completion_matches_scope(
    record: MappingProxyType, release: object, rights: object,
) -> None:
    scope = release.payload.scope
    expected_ceilings = {name: getattr(scope, name) for name in _EVIDENCE_RESOURCE_CEILINGS}
    pairs = (
        (record["release_sha256"], release.release_sha256),
        (record["source_rights_sha256"], rights.envelope_sha256),
        (record["workload_sha256"], scope.workload_sha256),
        (record["window_fingerprints"], list(scope.window_fingerprints)),
        (record["prepared_frame_ids"], list(scope.prepared_frame_ids)),
        (record["pts_timebase_evidence_sha256"], scope.pts_timebase_evidence_sha256),
        (record["resource_ceilings"], expected_ceilings),
        (record["encoded_input_count"], len(scope.window_fingerprints)),
        (record["constructor_count"], 1),
    )
    for actual, expected in pairs:
        if actual != expected:
            raise OrdinaryV2BuildDenied("BUILD_COMPLETION_EXPECTATION_MISMATCH")


def _verify_persisted_constructor_claim(
    reservation: object, release: object, binding: object, record: MappingProxyType,
) -> None:
    claim_path = Path(reservation.record_path).with_name(
        reservation.reservation_id + ".constructor-claim.json",
    )
    claim_raw = _read_pinned_build_file(
        claim_path, expected_sha256=record["constructor_claim_sha256"], max_bytes=16 * 1024,
    )
    claim = _parse_canonical_mapping(claim_raw, max_bytes=16 * 1024, label="BUILD_CONSTRUCTOR_CLAIM")
    scope = release.payload.scope
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id, "release_sha256": release.release_sha256,
        "attempt_id": scope.attempt_id, "binding_sha256": binding.sha256,
        "claimed_at": claim.get("claimed_at"), "test_only": False,
    }
    if claim != expected_claim or type(expected_claim["claimed_at"]) is not str:
        raise OrdinaryV2BuildDenied("BUILD_CONSTRUCTOR_CLAIM_RECONCILIATION_FAILED")
    if record["constructor_claim_sha256"] != hashlib.sha256(claim_raw).hexdigest():
        raise OrdinaryV2BuildDenied("BUILD_CONSTRUCTOR_CLAIM_RECONCILIATION_FAILED")


def _parent_reconcile_and_publish_build_with_helper_budget(
    *, config: OrdinaryV2BuildStartupConfig, provisional: MappingProxyType,
    operation_deadline: float,
) -> OrdinaryV2BuildReceipt:
    """Reverify terminal output and authority; publish operational success only in the parent."""
    from persistent_local_index.video_persistence import build_video_identity, video_revision_paths
    from .eg2_candidate_identity import OrdinaryV2BuildPrecallBinding, validate_ordinary_v2_build_binding
    from .ordinary_v2_build_authority import require_production_ordinary_v2_build_release

    evidence, record = _parse_provisional_completion_evidence(provisional)
    rights, release = _reconstruct_ordinary_v2_build_authority_from_startup(
        config, now_utc=datetime.now(timezone.utc), operation_deadline=operation_deadline,
    )
    require_production_ordinary_v2_build_release(release)
    expiry = _build_authority_expiry(release, rights)

    def check_parent_window() -> None:
        _require_build_publication_window(
            operation_deadline=operation_deadline, authority_expiry=expiry,
            now_utc=datetime.now(timezone.utc),
        )

    if rights.test_only or release.test_only:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_FINAL_AUTHORITY_OR_DEADLINE_REFUSED")
    check_parent_window()
    scope = release.payload.scope
    _validate_operational_completion_evidence(evidence, scope=scope)
    _verify_completion_matches_scope(record, release, rights)
    workload_raw = _read_pinned_build_file(
        Path(config.value["prepared_workload"]["path"]),
        expected_sha256=config.value["prepared_workload"]["sha256"], max_bytes=8 * 1024 * 1024,
    )
    check_parent_window()
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=scope.workload_sha256,
        expected_pts_timebase_evidence_sha256=scope.pts_timebase_evidence_sha256,
    )
    check_parent_window()
    identity = build_video_identity(workload.video_build_spec)
    if (identity.video_generation_id, identity.video_revision_id) != (scope.generation_id, scope.revision_id):
        raise OrdinaryV2BuildDenied("BUILD_PARENT_WORKLOAD_IDENTITY_MISMATCH")
    reservation = _validated_persisted_reservation(release=release, evidence=evidence)
    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    if binding.sha256 != record["precall_binding_sha256"]:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_BINDING_RECONCILIATION_FAILED")
    paths = video_revision_paths(
        Path(config.value["output"]["index_root"]), identity.video_generation_id, identity.video_revision_id,
    )
    # The shared completion publisher performs the complete provisional and
    # persisted inspection under its bounded exclusive output ownership. Avoid
    # the former blocking shared-lock inspection before that bounded boundary.
    check_parent_window()
    seal_raw = _read_pinned_build_file(
        paths.seal_receipt, expected_sha256=record["seal_raw_sha256"], max_bytes=4 * 1024 * 1024,
    )
    check_parent_window()
    seal = _parse_canonical_mapping(seal_raw, max_bytes=4 * 1024 * 1024, label="BUILD_SEAL")
    # Persisted reservation and constructor claim, rather than worker IPC, determine execution identity.
    _verify_persisted_constructor_claim(reservation, release, binding, record)
    check_parent_window()

    def validate_final_authority() -> None:
        validate_ordinary_v2_build_binding(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
        )

    validate_final_authority()
    _publish_parent_owned_build_completion(
        paths=paths, evidence=evidence, scope=scope, workload_identity=identity,
        source_rights=rights, release=release, reservation=reservation,
        binding_sha256=binding.sha256, operation_deadline=operation_deadline,
        authority_expiry=expiry, validate_final_authority=validate_final_authority,
    )
    return OrdinaryV2BuildReceipt(
        scope.generation_id, scope.revision_id, scope.attempt_id, scope.reservation_id,
        reservation.record_sha256, scope.workload_sha256, scope.window_fingerprints,
        seal, evidence.sha256, False,
    )


def build_ordinary_v2_video_index(
    *, selection: object, startup_config: object,
) -> OrdinaryV2BuildReceipt:
    """Run one independently reconstructed, parent-supervised production BUILD."""
    operation_started = time.monotonic()
    if selection is not True:
        raise OrdinaryV2BuildDenied("BUILD_SELECTION_REQUIRED")
    if type(startup_config) is not OrdinaryV2BuildStartupConfig or startup_config._seal is not _STARTUP_CONFIG_SEAL:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_NOT_VERIFIER_ISSUED")
    if hashlib.sha256(startup_config.to_bytes()).hexdigest() != startup_config.sha256:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_NOT_VERIFIER_ISSUED")
    # Start with the signed budget, then independently reconstruct authority in
    # the parent before process startup so the supervisor uses the earliest
    # release, rights, scope, and trust-status expiry. The child repeats this
    # verification before reservation/construction.
    pinned_wall_seconds = startup_config.expected_authority.get("max_wall_clock_seconds")
    if type(pinned_wall_seconds) is not int or pinned_wall_seconds <= 0:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_DEADLINE_INVALID")
    entry_deadline = operation_started + min(300.0, float(pinned_wall_seconds))
    try:
        authority_verification_now = datetime.now(timezone.utc)
        rights, release = _reconstruct_ordinary_v2_build_authority_from_startup(
            startup_config, now_utc=authority_verification_now, operation_deadline=entry_deadline,
        )
        from .ordinary_v2_build_authority import require_production_ordinary_v2_build_release
        require_production_ordinary_v2_build_release(release)
        if rights.test_only or release.test_only:
            raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")
        expected_expiry = _build_authority_expiry(release, rights)
        # Sample monotonic first and UTC immediately afterward. Mapping that
        # earlier monotonic value to the later UTC observation is conservative:
        # any clock-sampling gap shortens, never extends, the expiry cutoff.
        verified_monotonic = time.monotonic()
        verified_utc = datetime.now(timezone.utc)
        operation_deadline = _tighten_build_operation_deadline(
            operation_started=operation_started,
            current_deadline=entry_deadline, monotonic_now=verified_monotonic,
            max_wall_clock_seconds=pinned_wall_seconds,
            authority_expiry=expected_expiry, now_utc=verified_utc,
        )
        if operation_deadline <= time.monotonic():
            raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_OUTSIDE_VALIDITY_WINDOW")
    except Exception as exc:
        if isinstance(exc, OrdinaryV2BuildDenied):
            raise
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_DEADLINE_INVALID") from exc
    child_budget = min(300.0, operation_deadline - time.monotonic())
    if child_budget <= 0:
        raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED")
    provisional = _OrdinaryV2BuildSupervisor._run_child(
        _ordinary_v2_build_child, (startup_config.to_bytes(), startup_config.sha256, operation_deadline),
        deadline_seconds=child_budget,
    )
    if time.monotonic() >= operation_deadline:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_LATE_RESULT_REFUSED")
    return _parent_reconcile_and_publish_build(
        config=startup_config, provisional=provisional, operation_deadline=operation_deadline,
    )


def _is_aware_datetime(value: object) -> bool:
    return isinstance(value, datetime) and value.tzinfo is not None


def _tighten_build_operation_deadline(
    *, operation_started: float, current_deadline: float, monotonic_now: float,
    max_wall_clock_seconds: int, authority_expiry: datetime, now_utc: datetime,
) -> float:
    """Tighten the entry-time deadline without restarting the signed budget after preflight."""
    if not _is_aware_datetime(authority_expiry) or not _is_aware_datetime(now_utc):
        raise OrdinaryV2BuildDenied("BUILD_DEADLINE_INPUT_INVALID")
    if type(max_wall_clock_seconds) is not int or max_wall_clock_seconds <= 0:
        raise OrdinaryV2BuildDenied("BUILD_DEADLINE_INPUT_INVALID")
    expiry_remaining = (authority_expiry - now_utc).total_seconds()
    return min(current_deadline, operation_started + max_wall_clock_seconds,
               monotonic_now + expiry_remaining)


def _require_build_publication_window(*, operation_deadline: float, authority_expiry: datetime,
                                      now_utc: datetime) -> None:
    """Final fail-closed decision immediately before completion becomes visible."""
    if not _is_aware_datetime(authority_expiry) or not _is_aware_datetime(now_utc):
        raise OrdinaryV2BuildDenied("BUILD_PARENT_DEADLINE_OR_AUTHORITY_EXPIRED_BEFORE_PUBLICATION")
    if time.monotonic() >= operation_deadline or now_utc >= authority_expiry:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_DEADLINE_OR_AUTHORITY_EXPIRED_BEFORE_PUBLICATION")


def _revalidate_build_publication_authority(validator, *, operation_deadline: float,
                                           authority_expiry: datetime) -> None:
    """Run final authority verification, then immediately recheck time before publication."""
    validator()
    _require_build_publication_window(
        operation_deadline=operation_deadline, authority_expiry=authority_expiry,
        now_utc=datetime.now(timezone.utc),
    )


__all__ = [
    "OrdinaryV2BuildCompletionEvidence", "OrdinaryV2BuildDenied", "OrdinaryV2BuildReceipt",
    "build_ordinary_v2_video_index",
]

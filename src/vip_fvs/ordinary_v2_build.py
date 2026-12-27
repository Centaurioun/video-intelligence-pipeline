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


def load_ordinary_v2_build_startup_config(raw: bytes, *, expected_config_sha256: str) -> OrdinaryV2BuildStartupConfig:
    """Validate bounded canonical startup bytes against a separately supplied digest pin."""
    if (type(raw) is not bytes or len(raw) > 1024 * 1024 or type(expected_config_sha256) is not str
            or len(expected_config_sha256) != 64
            or any(char not in "0123456789abcdef" for char in expected_config_sha256)):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_IDENTITY_INVALID")
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != expected_config_sha256:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_DIGEST_MISMATCH")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_startup_json_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_JSON_INVALID") from exc
    from gate0.canonical_json import canonical_bytes
    if canonical_bytes(value) != raw:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_NONCANONICAL")
    if type(value) is not dict or set(value) != _STARTUP_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    if value["schema_id"] != _STARTUP_SCHEMA:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_SCHEMA_INVALID")
    for section, allowed in _STARTUP_BLOCK_FIELDS.items():
        if section == "trust":
            continue
        container = value[section]
        if type(container) is not dict or set(container) != allowed:
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    rights_trust = value["source_rights"]["trust"]
    if type(rights_trust) is not dict or set(rights_trust) != _STARTUP_BLOCK_FIELDS["trust"]:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED")
    for section, allowed in _STARTUP_BLOCK_FIELDS.items():
        if section == "trust":
            continue
        for field in allowed:
            item = value[section][field]
            if field in _STARTUP_PATH_FIELDS:
                path = Path(item) if type(item) is str else None
                if (path is None or not path.is_absolute() or str(path) != item
                        or any(part in {".", ".."} for part in path.parts)):
                    raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_PATH_IS_UNSAFE")
            elif field in _STARTUP_DIGEST_FIELDS:
                if (type(item) is not str or len(item) != 64
                        or any(char not in "0123456789abcdef" for char in item)):
                    raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_DIGEST_INVALID")
            elif field in _STARTUP_TEXT_FIELDS and (type(item) is not str or not item):
                raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_TEXT_INVALID")
    for field in _STARTUP_FIELDS:
        if field == "source_rights":
            nested = rights_trust
        elif field == "build_trust":
            nested = value[field]
        else:
            continue
        for nested_field, item in nested.items():
            if nested_field in _STARTUP_PATH_FIELDS:
                path = Path(item) if type(item) is str else None
                if (path is None or not path.is_absolute() or str(path) != item
                        or any(part in {".", ".."} for part in path.parts)):
                    raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_PATH_IS_UNSAFE")
            elif nested_field in _STARTUP_DIGEST_FIELDS:
                if (type(item) is not str or len(item) != 64
                        or any(char not in "0123456789abcdef" for char in item)):
                    raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_DIGEST_INVALID")
            elif nested_field in _STARTUP_TEXT_FIELDS and (type(item) is not str or not item):
                raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_TEXT_INVALID")
    for section, required in (("expected_authority", {"window_fingerprints", "prepared_frame_ids"}),):
        for field in required:
            items = value[section][field]
            if (type(items) is not list or not items
                    or any(type(item) is not str or not item for item in items)
                    or len(items) != len(set(items))):
                raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_LIST_INVALID")
    try:
        from .source_authority.contracts import _scope_from_dict
        expected_scope = _scope_from_dict("ORDINARY_V2_BUILD", value["expected_authority"])
    except (TypeError, ValueError, KeyError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTED_AUTHORITY_INVALID") from exc
    if (value["source_rights"]["sha256"] != expected_scope.source_rights_grant_sha256
            or value["prepared_workload"]["sha256"] != expected_scope.workload_sha256
            or value["application"]["commit"] != expected_scope.application_commit
            or value["application"]["tree"] != expected_scope.application_tree
            or value["application"]["implementation_digests"] != dict(expected_scope.implementation_digests)
            or value["runtime"]["model_revision"] != expected_scope.model_revision
            or value["runtime"]["model_inventory_sha256"] != expected_scope.model_inventory_sha256
            or value["runtime"]["weights_sha256"] != expected_scope.weights_sha256
            or value["runtime"]["processor_digest"] != expected_scope.processor_digest
            or value["runtime"]["runtime_lock_sha256"] != expected_scope.runtime_lock_sha256
            or value["runtime"]["package_set_sha256"] != expected_scope.package_set_sha256
            or value["runtime"]["effective_modality_config_sha256"] != expected_scope.effective_modality_config_sha256
            or value["runtime"]["point_profile_fingerprint"] != expected_scope.point_profile_fingerprint
            or value["runtime"]["video_profile_fingerprint"] != expected_scope.video_profile_fingerprint
            or value["output"]["index_root"] != expected_scope.output_root
            or value["output"]["namespace"] != f"{expected_scope.generation_id}/{expected_scope.revision_id}"
            or value["expected_authority"]["window_fingerprints"] != list(expected_scope.window_fingerprints)
            or value["expected_authority"]["prepared_frame_ids"] != list(expected_scope.prepared_frame_ids)):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_EXPECTATION_CROSS_BINDING_MISMATCH")
    from .ordinary_v2_build_authority import _RESERVATION_ROOT
    if value["output"]["reservation_root"] != str(_RESERVATION_ROOT):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_RESERVATION_ROOT_MISMATCH")
    app = value["application"]
    if (type(app["commit"]) is not str or len(app["commit"]) not in {40, 64}
            or any(char not in "0123456789abcdef" for char in app["commit"])
            or type(app["tree"]) is not str or len(app["tree"]) not in {40, 64}
            or any(char not in "0123456789abcdef" for char in app["tree"])
            or type(app["implementation_digests"]) is not dict
            or not _REQUIRED_BUILD_IMPLEMENTATIONS.issubset(app["implementation_digests"])):
        raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_APPLICATION_IDENTITY_INVALID")
    for locator, digest in app["implementation_digests"].items():
        if (type(locator) is not str
                or not (locator.startswith("src/vip_fvs/")
                        or locator == "src/gate0/canonical_json.py"
                        or locator == "experiments/persistent_local_index/storage.py"
                        or locator == "experiments/persistent_local_index/video_persistence.py")
                or ".." in Path(locator).parts
                or "\\" in locator or type(digest) is not str or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)):
            raise OrdinaryV2BuildDenied("BUILD_STARTUP_CONFIG_IMPLEMENTATION_IDENTITY_INVALID")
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
        from . import local_v2_authority, ordinary_v2_admission
        from .ordinary_v2_build_authority import (
            verify_ordinary_v2_build_release, require_production_ordinary_v2_build_release,
        )
        from .source_authority.contracts import ExpectedGrantScope, parse_envelope

        rights_cfg = value["source_rights"]["trust"]
        rights_trust = local_v2_authority.load_local_v2_trust_snapshot(
            _read_pinned_build_file(Path(rights_cfg["config_path"]),
                                    expected_sha256=rights_cfg["config_sha256"], max_bytes=1024 * 1024),
            _read_pinned_build_file(Path(rights_cfg["status_path"]),
                                    expected_sha256=rights_cfg["status_sha256"], max_bytes=1024 * 1024),
            expected_config_sha256=rights_cfg["config_sha256"],
            expected_status_sha256=rights_cfg["status_sha256"],
            expected_issuer_ref=rights_cfg["issuer_id"], expected_fingerprint=rights_cfg["fingerprint"],
            expected_purpose="ORDINARY_V2_SOURCE_RIGHTS", now_utc=now_utc,
        )
        rights_raw = _read_pinned_build_file(
            Path(value["source_rights"]["path"]), expected_sha256=value["source_rights"]["sha256"],
            max_bytes=4 * 1024 * 1024,
        )
        rights_envelope = parse_envelope(rights_raw)
        rights_payload = rights_envelope.payload
        rights_scope = rights_payload.scope
        rights_expected = ExpectedGrantScope(
            rights_payload.purpose, rights_payload.operations, rights_payload.artifact_types,
            rights_payload.retention_scope, rights_scope,
        )
        rights = ordinary_v2_admission.verify_ordinary_v2_source_rights(
            rights_raw, expected_sha256=value["source_rights"]["sha256"],
            expected_trust_config_sha256=rights_cfg["config_sha256"],
            expected_status_sha256=rights_cfg["status_sha256"], expected_scope=rights_expected,
            trust=rights_trust, now_utc=now_utc,
        )
        build_cfg = value["build_trust"]
        build_trust = local_v2_authority.load_local_v2_trust_snapshot(
            _read_pinned_build_file(Path(build_cfg["config_path"]),
                                    expected_sha256=build_cfg["config_sha256"], max_bytes=1024 * 1024),
            _read_pinned_build_file(Path(build_cfg["status_path"]),
                                    expected_sha256=build_cfg["status_sha256"], max_bytes=1024 * 1024),
            expected_config_sha256=build_cfg["config_sha256"],
            expected_status_sha256=build_cfg["status_sha256"],
            expected_issuer_ref=build_cfg["issuer_id"], expected_fingerprint=build_cfg["fingerprint"],
            expected_purpose="ORDINARY_V2_BUILD", now_utc=now_utc,
        )
        release_raw = _read_pinned_build_file(
            Path(value["build_release"]["path"]), expected_sha256=value["build_release"]["sha256"],
            max_bytes=4 * 1024 * 1024,
        )
        scope = json.loads(canonical_bytes(config.expected_authority))
        from .source_authority.contracts import _scope_from_dict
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
    if rights.test_only or build_trust.test_only or release.test_only:
        raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")
    try:
        require_production_ordinary_v2_build_release(release)
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED") from exc
    if rights.envelope_sha256 != expected_build_scope.source_rights_grant_sha256:
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_SCOPE_MISMATCH")
    owner_record = value["owner_manifest"]
    owner_raw = _read_pinned_build_file(
        Path(owner_record["path"]), expected_sha256=owner_record["sha256"], max_bytes=4 * 1024 * 1024,
    )
    try:
        owner = _parse_canonical_mapping(owner_raw, max_bytes=4 * 1024 * 1024, label="BUILD_OWNER_MANIFEST")
    except OrdinaryV2BuildDenied:
        raise
    if (rights.payload.scope.owner_manifest_sha256 != owner_record["sha256"]
            or rights.payload.scope.authorization_ref != owner_record["authorization_ref"]
            or owner.get("authorization_ref") != owner_record["authorization_ref"]
            or (rights.payload.scope.source_id, rights.payload.scope.source_revision,
                rights.payload.scope.source_sha256)
            != (expected_build_scope.source_id, expected_build_scope.source_revision,
                expected_build_scope.source_sha256)):
        raise OrdinaryV2BuildDenied("BUILD_SOURCE_RIGHTS_OWNER_BINDING_MISMATCH")
    return rights, release


def _reconstruct_ordinary_v2_build_inputs(
    config: OrdinaryV2BuildStartupConfig, *, now_utc: datetime, operation_deadline: float,
):
    """Verify qualification/application identity and reconstruct only pinned prepared inputs."""
    from .eg2_candidate_identity import load_trusted_precall_binding
    from .eg2_model_loader import _build_direct_modality_eg2_profiles
    from .local_semantic import DirectModalityEG2Identity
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
    from .eg2_candidate_identity import EG2CandidatePrecallBinding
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
    if (tuple(profile.profile_fingerprint for profile in profiles)
            != (scope.point_profile_fingerprint, scope.video_profile_fingerprint)
            or technical.profiles[0].profile_fingerprint != scope.point_profile_fingerprint
            or technical.profiles[1].profile_fingerprint != scope.video_profile_fingerprint):
        raise OrdinaryV2BuildDenied("BUILD_QUALIFIED_PROFILE_COMMITMENT_MISMATCH")
    if direct_identity.representation_version != 2:
        raise OrdinaryV2BuildDenied("BUILD_PRODUCTION_REPRESENTATION_INVALID")
    runtime = value["runtime"]
    if any(runtime[name] != getattr(scope, name) for name in (
        "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
        "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
        "video_profile_fingerprint",
    )):
        raise OrdinaryV2BuildDenied("BUILD_QUALIFIED_RUNTIME_COMMITMENT_MISMATCH")

    application = value["application"]
    repository_root = Path(__file__).resolve().parents[2]
    if (application["commit"] != scope.application_commit or application["tree"] != scope.application_tree
            or application["implementation_digests"] != dict(scope.implementation_digests)):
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
    if (head != application["commit"] or tree != application["tree"]):
        raise OrdinaryV2BuildDenied("BUILD_CURRENT_APPLICATION_COMMIT_OR_TREE_MISMATCH")
    for locator, expected_sha256 in application["implementation_digests"].items():
        implementation_path = repository_root / locator
        implementation_raw = _read_pinned_build_file(
            implementation_path, expected_sha256=expected_sha256, max_bytes=16 * 1024 * 1024,
        )
        _verify_build_implementation_git_blob(
            commit=application["commit"], repository_root=repository_root,
            locator=locator, implementation_raw=implementation_raw, operation_deadline=operation_deadline,
        )
    _require_build_implementation_identities(application["implementation_digests"])
    _verify_current_build_runtime_identity(record, direct_identity, repository_root)
    _verify_build_model_inventory(value["runtime"]["model_root"], scope.model_inventory_sha256)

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
    if ((source["source_id"], source["source_revision_id"], source["source_sha256"])
            != (scope.source_id, scope.source_revision, scope.source_sha256)
            or fps != scope.window_fingerprints or frame_ids != scope.prepared_frame_ids
            or workload.sha256 != scope.workload_sha256
            or workload.pts_timebase_evidence_sha256 != scope.pts_timebase_evidence_sha256):
        raise OrdinaryV2BuildDenied("BUILD_PREPARED_WORKLOAD_SCOPE_MISMATCH")
    _require_workload_authorization_refs(manifest, rights.payload.scope.authorization_ref)
    windows = reconstruct_ordinary_v2_prepared_windows(
        workload, artifact_root=Path(workload_record["artifact_root"]),
    )
    from persistent_local_index.video_persistence import build_video_identity
    identity = build_video_identity(workload.video_build_spec)
    _require_video_spec_profile_matches(workload.video_build_spec, profiles[1])
    if ((identity.video_generation_id, identity.video_revision_id)
            != (scope.generation_id, scope.revision_id)
            or tuple(row["window_fingerprint"] for row in identity.expected_coverage) != scope.window_fingerprints
            or str(Path(value["output"]["index_root"])) != scope.output_root
            or value["output"]["namespace"] != f"{scope.generation_id}/{scope.revision_id}"):
        raise OrdinaryV2BuildDenied("BUILD_PERSISTENCE_IDENTITY_OR_NAMESPACE_MISMATCH")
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
    if (str(executable) != record["lexical_interpreter"]
            or interpreter_sha != identity.lexical_interpreter_sha256
            or str(Path(sys.prefix).resolve()) != record["environment_prefix"]
            or sys.version.split()[0] != record["python_version"]
            or observed_platform != record["platform"]
            or runtime["id"] != identity.runtime_identity
            or runtime["lock_sha256"] != identity.runtime_lock_sha256
            or lock_sha != identity.runtime_lock_sha256
            or package_sha != identity.package_set_sha256):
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
    if (dict(spec.space) != expected_space or dict(spec.policy) != expected_policy
            or spec.runtime_identity != video_profile.profile_fingerprint
            or spec.qualification_mode != "REAL_EG2"):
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
    if type(raw) is not bytes or not raw or len(raw) > max_bytes:
        raise OrdinaryV2BuildDenied(f"{label}_SIZE_INVALID")
    try:
        value = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_startup_json_object,
            parse_constant=lambda _: (_ for _ in ()).throw(OrdinaryV2BuildDenied(f"{label}_NONFINITE_NUMBER")),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OrdinaryV2BuildDenied(f"{label}_JSON_INVALID") from exc
    from gate0.canonical_json import canonical_bytes
    if type(value) is not dict or canonical_bytes(value) != raw:
        raise OrdinaryV2BuildDenied(f"{label}_NONCANONICAL")
    return value


def ordinary_v2_pts_timebase_sha256(manifest: object) -> str:
    """Digest the closed source/window/frame identity and source-native coordinate projection."""
    from gate0.canonical_json import canonical_bytes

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
        if type(row) is not dict or type(row.get("window")) is not dict or type(row.get("frames")) is not list:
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


def load_ordinary_v2_prepared_workload(
    raw: bytes, *, expected_workload_sha256: str, expected_pts_timebase_evidence_sha256: str,
) -> OrdinaryV2PreparedWorkload:
    """Load a closed ordinary BUILD manifest using two independently pinned commitments."""
    for digest in (expected_workload_sha256, expected_pts_timebase_evidence_sha256):
        if (type(digest) is not str or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_EXPECTED_DIGEST_INVALID")
    if type(raw) is not bytes or len(raw) > 8 * 1024 * 1024:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SIZE_INVALID")
    workload_sha256 = hashlib.sha256(raw).hexdigest()
    if workload_sha256 != expected_workload_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_DIGEST_MISMATCH")
    value = _parse_canonical_mapping(raw, max_bytes=8 * 1024 * 1024, label="BUILD_WORKLOAD")
    if set(value) != _PREPARED_WORKLOAD_FIELDS or value.get("schema_id") != _PREPARED_WORKLOAD_SCHEMA:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FIELDS_OR_SCHEMA_INVALID")
    source = value["source_identity"]
    if type(source) is not dict or set(source) != _PREPARED_SOURCE_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")
    if any(type(source[name]) is not str or not source[name] for name in ("source_id", "source_revision_id")):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")
    if (type(source["source_sha256"]) is not str or len(source["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in source["source_sha256"])):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SOURCE_IDENTITY_INVALID")

    spec_value = value["video_build_spec"]
    if type(spec_value) is not dict or set(spec_value) != _PREPARED_SPEC_FIELDS:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SPEC_FIELDS_INVALID")
    if (type(spec_value["space"]) is not dict or set(spec_value["space"]) != _PREPARED_SPACE_FIELDS
            or type(spec_value["policy"]) is not dict or set(spec_value["policy"]) != _PREPARED_POLICY_FIELDS):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_SPEC_FIELDS_INVALID")
    inventory = value["declared_inventory"]
    occurrence_bindings = value["occurrence_bindings"]
    coverage = spec_value["expected_coverage"]
    windows = value["windows"]
    if (type(inventory) is not list or not inventory or type(occurrence_bindings) is not list
            or not occurrence_bindings or type(coverage) is not list or not coverage
            or type(windows) is not list or len(windows) != len(coverage)):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_OR_COVERAGE_INVALID")
    if inventory != spec_value["declared_inventory"]:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_MISMATCH")
    for row in inventory:
        if type(row) is not dict or set(row) != _PREPARED_INVENTORY_FIELDS:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_INVALID")
        if (type(row["inventory_ordinal"]) is not int or row["inventory_ordinal"] < 0
                or row["source_revision_id"] != source["source_revision_id"]
                or row["source_sha256"] != source["source_sha256"]):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_INVALID")
    if len({row["occurrence_id"] for row in inventory}) != len(inventory):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_INVENTORY_DUPLICATE")
    flattened_bindings: list[dict[str, object]] = []
    all_frame_ids: list[str] = []
    constructed_windows = []
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
    for ordinal, (expected, row) in enumerate(zip(coverage, windows, strict=True)):
        if (type(expected) is not dict or set(expected) != _PREPARED_COVERAGE_FIELDS
                or type(row) is not dict or set(row) != _PREPARED_WINDOW_FIELDS):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FIELDS_INVALID")
        window = row["window"]
        if type(window) is not dict or set(window) != _PREPARED_WINDOW_ID_FIELDS:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_IDENTITY_INVALID")
        if expected["expected_ordinal"] != ordinal or any(window[name] != expected[name] for name in _PREPARED_WINDOW_ID_FIELDS):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_ORDER_OR_COVERAGE_MISMATCH")
        frames = row["frames"]
        if type(frames) is not list or not frames:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAMES_INVALID")
        built_frames: list[OrderedVideoFrame] = []
        prior_pts: int | None = None
        for frame in frames:
            if type(frame) is not dict or set(frame) != _PREPARED_FRAME_FIELDS:
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
            if (type(frame["frame_id"]) is not str or not frame["frame_id"]
                    or type(frame["pts"]) is not int or frame["pts"] < 0
                    or not window["start_pts"] <= frame["pts"] < window["end_pts_exclusive"]
                    or (prior_pts is not None and frame["pts"] <= prior_pts)):
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_INVALID")
            prior_pts = frame["pts"]
            all_frame_ids.append(frame["frame_id"])
            locator = frame["artifact_locator"]
            locator_path = Path(locator) if type(locator) is str else None
            if (locator_path is None or locator_path.is_absolute() or not locator or str(locator_path) != locator
                    or "\\" in locator or any(part in {"", ".", ".."} for part in locator_path.parts)):
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_LOCATOR_INVALID")
            for field in ("artifact_sha256", "decoded_input_sha256"):
                digest = frame[field]
                if (type(digest) is not str or len(digest) != 64
                        or any(char not in "0123456789abcdef" for char in digest)):
                    raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DIGEST_INVALID")
            if frame["decoded_input_sha256"] != frame["artifact_sha256"]:
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_IDENTITY_MISMATCH")
            if (frame["media_type"] not in {"image/png", "image/jpeg"}
                    or type(frame["width"]) is not int or not 1 <= frame["width"] <= 8192
                    or type(frame["height"]) is not int or not 1 <= frame["height"] <= 8192
                    or frame["width"] * frame["height"] > 32_000_000
                    or type(frame["byte_length"]) is not int or not 1 <= frame["byte_length"] <= 20 * 1024 * 1024):
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_BOUNDS_INVALID")
            built_frames.append(OrderedVideoFrame(
                frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], None,
            ))
        if (type(row["window_fingerprint"]) is not str or len(row["window_fingerprint"]) != 64
                or any(char not in "0123456789abcdef" for char in row["window_fingerprint"])):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FINGERPRINT_INVALID")
        built = OrderedVideoWindow(
            source_sha256=window["source_sha256"], stream_index=window["stream_index"],
            start_pts=window["start_pts"], end_pts_exclusive=window["end_pts_exclusive"],
            timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
            construction_id=window["construction_id"], sampling_policy_id=window["sampling_policy_id"],
            sampling_policy_version=window["sampling_policy_version"], frames=tuple(built_frames),
        )
        fingerprint = ordered_video_window_fingerprint(built)
        if (fingerprint != row["window_fingerprint"] or fingerprint != expected["window_fingerprint"]
                or expected["source_sha256"] != source["source_sha256"]):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_WINDOW_FINGERPRINT_MISMATCH")
        bindings = expected["occurrence_bindings"]
        if type(bindings) is not list or not bindings:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_INVALID")
        for binding in bindings:
            if type(binding) is not dict or set(binding) != _PREPARED_BINDING_FIELDS:
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_INVALID")
            flattened_bindings.append(binding)
        constructed_windows.append(built)
    if occurrence_bindings != flattened_bindings:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_OCCURRENCE_BINDINGS_MISMATCH")
    if len(set(all_frame_ids)) != len(all_frame_ids):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_DUPLICATE")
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
    except (TypeError, ValueError, KeyError) as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PERSISTENCE_IDENTITY_INVALID") from exc
    actual_pts_sha256 = ordinary_v2_pts_timebase_sha256(value)
    if actual_pts_sha256 != expected_pts_timebase_evidence_sha256:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_PTS_TIMEBASE_COMMITMENT_MISMATCH")
    return OrdinaryV2PreparedWorkload(
        raw, workload_sha256, actual_pts_sha256, _freeze_startup_value(value), build_spec, _PREPARED_WORKLOAD_SEAL,
    )


def _open_absolute_directory_nofollow(path: Path) -> int:
    if not isinstance(path, Path) or not path.is_absolute() or str(path) != str(Path(path)) or len(path.parts) < 2:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
    directory_fd = os.open(os.sep, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        for part in path.parts[1:]:
            if part in {"", ".", ".."}:
                raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
            next_fd = os.open(
                part, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=directory_fd,
            )
            os.close(directory_fd)
            directory_fd = next_fd
        if not stat.S_ISDIR(os.fstat(directory_fd).st_mode):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_ARTIFACT_ROOT_INVALID")
        return directory_fd
    except BaseException:
        os.close(directory_fd)
        raise


def _read_pinned_build_file(path: Path, *, expected_sha256: str, max_bytes: int) -> bytes:
    if (not isinstance(path, Path) or not path.is_absolute() or str(path) != str(Path(path))
            or path.name in {"", ".", ".."} or type(max_bytes) is not int or max_bytes <= 0
            or type(expected_sha256) is not str or len(expected_sha256) != 64
            or any(char not in "0123456789abcdef" for char in expected_sha256)):
        raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_IDENTITY_INVALID")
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
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > max_bytes:
            raise OrdinaryV2BuildDenied("BUILD_PINNED_FILE_SIZE_INVALID")
        raw = bytearray()
        while len(raw) <= max_bytes:
            block = os.read(file_fd, min(64 * 1024, max_bytes + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        after = os.fstat(file_fd)
        identity_before = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size,
                           before.st_mtime_ns, before.st_ctime_ns)
        identity_after = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size,
                          after.st_mtime_ns, after.st_ctime_ns)
        if len(raw) > max_bytes or identity_before != identity_after:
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
    parts = Path(locator).parts
    if (not parts or Path(locator).is_absolute() or "\\" in locator
            or str(Path(locator)) != locator or any(part in {"", ".", ".."} for part in parts)):
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_LOCATOR_INVALID")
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
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != expected_bytes
                or before.st_size > max_bytes):
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_INVALID")
        raw = bytearray()
        while len(raw) <= max_bytes:
            block = os.read(file_fd, min(64 * 1024, max_bytes + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        after = os.fstat(file_fd)
        identity_before = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size,
                           before.st_mtime_ns, before.st_ctime_ns)
        identity_after = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size,
                          after.st_mtime_ns, after.st_ctime_ns)
        if len(raw) != expected_bytes or len(raw) > max_bytes or identity_before != identity_after:
            raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_UNSTABLE")
        return bytes(raw)
    except OSError as exc:
        raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_UNAVAILABLE") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        os.close(current_fd)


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
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    reconstructed: list[OrderedVideoWindow] = []
    try:
        for row in workload.manifest["windows"]:
            window = row["window"]
            frames: list[OrderedVideoFrame] = []
            for frame in row["frames"]:
                raw = _read_prepared_artifact(
                    root_fd, frame["artifact_locator"], expected_bytes=frame["byte_length"],
                    max_bytes=20 * 1024 * 1024,
                )
                if hashlib.sha256(raw).hexdigest() != frame["artifact_sha256"]:
                    raise OrdinaryV2BuildDenied("BUILD_WORKLOAD_FRAME_ARTIFACT_DIGEST_MISMATCH")
                try:
                    import io
                    from PIL import Image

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
                frames.append(OrderedVideoFrame(
                    frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], payload,
                ))
            reconstructed.append(OrderedVideoWindow(
                source_sha256=window["source_sha256"], stream_index=window["stream_index"],
                start_pts=window["start_pts"], end_pts_exclusive=window["end_pts_exclusive"],
                timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
                construction_id=window["construction_id"], sampling_policy_id=window["sampling_policy_id"],
                sampling_policy_version=window["sampling_policy_version"], frames=tuple(frames),
            ))
    finally:
        os.close(root_fd)
    from .eg2_runtime import ordered_video_window_fingerprint

    if tuple(ordered_video_window_fingerprint(window) for window in reconstructed) != tuple(
            row["window_fingerprint"] for row in workload.manifest["windows"]):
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
        for name in _EVIDENCE_DIGESTS:
            digest = value[name]
            if (type(digest) is not str or len(digest) != 64
                    or any(char not in "0123456789abcdef" for char in digest)):
                raise ValueError(f"ordinary BUILD evidence digest is invalid: {name}")
        for name in _EVIDENCE_FIELDS - _EVIDENCE_DIGESTS - {
            "implementation_digests", "window_fingerprints", "prepared_frame_ids",
            "resource_observations", "resource_ceilings", "encoded_input_count", "constructor_count",
        }:
            if type(value[name]) is not str or not value[name]:
                raise ValueError(f"ordinary BUILD evidence text is invalid: {name}")
        if value["terminal_disposition"] not in {
            "SUCCEEDED", "FAILED", "INTERRUPTED", "EXPIRED", "CANCELLED", "NOT_REAPED",
        }:
            raise ValueError("ordinary BUILD evidence terminal disposition is invalid")
        if (type(value["encoded_input_count"]) is not int or value["encoded_input_count"] < 0
                or type(value["constructor_count"]) is not int or value["constructor_count"] < 0
                or (value["terminal_disposition"] == "SUCCEEDED" and value["constructor_count"] != 1)):
            raise ValueError("ordinary BUILD evidence execution counts are invalid")
        if (not isinstance(value["window_fingerprints"], list) or not value["window_fingerprints"]
                or not isinstance(value["prepared_frame_ids"], list) or not value["prepared_frame_ids"]
                or any(type(item) is not str or not item for item in value["prepared_frame_ids"])
                or any(type(item) is not str or len(item) != 64
                       or any(c not in "0123456789abcdef" for c in item)
                       for item in value["window_fingerprints"])):
            raise ValueError("ordinary BUILD evidence workload lists are invalid")
        if (type(value["implementation_digests"]) is not dict or not value["implementation_digests"]):
            raise ValueError("ordinary BUILD evidence implementation identity is invalid")
        for path, digest in value["implementation_digests"].items():
            if (type(path) is not str
                    or not (path.startswith("src/vip_fvs/")
                            or path == "src/gate0/canonical_json.py"
                            or path == "experiments/persistent_local_index/storage.py"
                            or path == "experiments/persistent_local_index/video_persistence.py")
                    or ".." in Path(path).parts or "\\" in path):
                raise ValueError("ordinary BUILD evidence implementation path is invalid")
            if type(digest) is not str or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("ordinary BUILD evidence implementation digest is invalid")
        observations, ceilings = value["resource_observations"], value["resource_ceilings"]
        if (not isinstance(observations, dict) or set(observations) != _EVIDENCE_RESOURCE_OBSERVATIONS
                or any(v is not None and (type(v) is not int or v < 0) for v in observations.values())):
            raise ValueError("ordinary BUILD evidence resource observation is invalid")
        if (not isinstance(ceilings, dict) or set(ceilings) != _EVIDENCE_RESOURCE_CEILINGS
                or any(type(v) is not int or v <= 0 for v in ceilings.values())):
            raise ValueError("ordinary BUILD evidence resource ceilings are invalid")
        output_root = Path(value["output_root"])
        if (not output_root.is_absolute() or str(output_root) != value["output_root"]
                or any(part in {".", ".."} for part in output_root.parts)):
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

    @classmethod
    def _run_child_for_test(cls, target, args, *, deadline_seconds: float):
        """Private worker-injection seam for nonqualifying lifecycle tests only."""
        if (not callable(target) or type(args) is not tuple
                or type(deadline_seconds) not in (int, float)
                or not 0.1 <= deadline_seconds <= 300):
            raise OrdinaryV2BuildDenied("BUILD_SUPERVISOR_TEST_INPUT_INVALID")
        return cls._run_child(target, args, deadline_seconds=deadline_seconds)

    @classmethod
    def _run_child(cls, target, args, *, deadline_seconds: float):
        started = time.monotonic()
        deadline = started + deadline_seconds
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
        raw: bytes | None = None
        try:
            try:
                raw = cls._receive_bounded_message(parent, deadline=deadline)
            except TimeoutError as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_DEADLINE_EXCEEDED") from exc
            except (EOFError, OSError, ValueError) as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID") from exc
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
            if raw is None or not raw or len(raw) > cls._MAX_MESSAGE_BYTES:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID")
            try:
                message = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_startup_json_object)
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_INVALID") from exc
            from gate0.canonical_json import canonical_bytes
            if canonical_bytes(message) != raw or type(message) is not dict:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_NONCANONICAL")
            if message.get("schema_id") != "vip07.ordinary-v2-build-child-result.v1":
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_FIELDS_INVALID")
            if message.get("kind") == "rejected":
                if (set(message) != {"schema_id", "kind", "code"}
                        or type(message.get("code")) is not str
                        or not message["code"].isupper()
                        or not message["code"].replace("_", "").isalnum()):
                    raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_REJECTION_INVALID")
                raise OrdinaryV2BuildDenied("BUILD_CHILD_REJECTED:" + message["code"])
            required = {"schema_id", "kind", "attempt_id", "generation_id", "revision_id", "completion_evidence_b64"}
            if set(message) != required:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_FIELDS_INVALID")
            if (message.get("kind") != "provisional" or any(
                    type(message.get(name)) is not str or not message[name] or len(message[name]) > 128
                    for name in ("attempt_id", "generation_id", "revision_id"))):
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_RESULT_INVALID")
            encoded = message.get("completion_evidence_b64")
            if type(encoded) is not str or len(encoded) > 48 * 1024:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_RESULT_OVERSIZED")
            try:
                import base64

                evidence_raw = base64.b64decode(encoded, validate=True)
            except (ValueError, base64.binascii.Error) as exc:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_EVIDENCE_INVALID") from exc
            if base64.b64encode(evidence_raw).decode("ascii") != encoded or len(evidence_raw) > 36 * 1024:
                raise OrdinaryV2BuildDenied("BUILD_CHILD_IPC_EVIDENCE_INVALID")
            return MappingProxyType({**message, "completion_evidence_bytes": evidence_raw})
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

    @classmethod
    def _terminate_and_reap(cls, process) -> None:
        pid = process.pid
        if pid is None:
            return
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            if process.is_alive():
                process.terminate()
        except OSError:
            if process.is_alive():
                process.terminate()
        term_deadline = time.monotonic() + cls._TERMINATION_GRACE_SECONDS
        while cls._process_group_alive(pid) and time.monotonic() < term_deadline:
            process.join(min(0.02, max(0.0, term_deadline - time.monotonic())))
            time.sleep(0.01)
        if cls._process_group_alive(pid):
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                if process.is_alive():
                    process.kill() if hasattr(process, "kill") else process.terminate()
            except OSError:
                if process.is_alive() and hasattr(process, "kill"):
                    process.kill()
                elif process.is_alive():
                    process.terminate()
        reap_deadline = time.monotonic() + cls._REAP_GRACE_SECONDS
        while cls._process_group_alive(pid) and time.monotonic() < reap_deadline:
            process.join(min(0.02, max(0.0, reap_deadline - time.monotonic())))
            time.sleep(0.01)
        if process.is_alive():
            process.kill() if hasattr(process, "kill") else process.terminate()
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


def _next_encoded_chunk(
    windows: Sequence[object], ordinal: int, remaining_budget: int, batch_size: int = 16
) -> tuple[object, ...]:
    if remaining_budget <= 0:
        raise OrdinaryV2BuildDenied("BUILD_ENCODED_INPUT_BUDGET_EXCEEDED")
    chunk_size = min(batch_size, len(windows) - ordinal, remaining_budget)
    return tuple(windows[ordinal:ordinal + chunk_size])


def _stage_encoded_chunk(
    build_session: object,
    chunk: Sequence[object],
    batch: object,
    expected_slice: Sequence[dict[str, object]],
) -> None:
    if len(batch.receipts) != len(chunk) or batch.vectors.shape[0] != len(chunk):
        raise OrdinaryV2BuildDenied("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")
    for offset, window in enumerate(chunk):
        build_session.stage(
            window, batch.receipts[offset], expected_slice[offset]["occurrence_bindings"], batch.vectors[offset]
        )


def _streaming_revision_inventory(paths: object) -> dict[str, str]:
    from persistent_local_index.video_persistence import sha256_file_streaming

    return {
        "manifest": sha256_file_streaming(paths.manifest),
        "database": sha256_file_streaming(paths.database),
        "vectors": sha256_file_streaming(paths.vectors),
        "seal": sha256_file_streaming(paths.seal_receipt),
    }


def _build_prepared_video_revision(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path, test_fixture: bool,
) -> _OrdinaryV2BuildWorkerResult:
    """Shared ordered persistence path; authority classification is fixed by its private caller."""
    from persistent_local_index.video_persistence import (
        VideoBuildSession, VideoBuildSpec, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from .eg2_candidate_identity import _ordinary_v2_build_test_scope, ordinary_v2_build_loader_scope
    from .eg2_model_loader import load_controlled_local_eg2_runtime
    from .eg2_runtime import OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from .local_semantic import CheckedRealEG2Runtime
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )
    from .source_authority.contracts import OrdinaryV2BuildScope
    import numpy as np

    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or release.test_only is not test_fixture or type(reservation) is not OrdinaryV2BuildReservation
            or reservation._seal is not _RESERVATION_SEAL or reservation.test_only is not test_fixture
            or type(expected_scope) is not OrdinaryV2BuildScope
            or release.payload.scope != expected_scope):
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")
    if type(video_spec) is not VideoBuildSpec or not isinstance(index_root, Path):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_OR_ROOT_INVALID")
    windows = tuple(windows)
    if (not windows or any(type(window) is not OrderedVideoWindow for window in windows)
            or len(windows) != len(expected_scope.window_fingerprints)):
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_SET_INVALID")
    workload = build_video_identity(video_spec)
    paths = video_revision_paths(index_root, workload.video_generation_id, workload.video_revision_id)
    if (str(index_root) != expected_scope.output_root
            or workload.video_generation_id != expected_scope.generation_id
            or workload.video_revision_id != expected_scope.revision_id
            or tuple(item["window_fingerprint"] for item in workload.expected_coverage)
            != expected_scope.window_fingerprints):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_EXPECTATION_MISMATCH")
    from .eg2_runtime import ordered_video_window_fingerprint
    actual_fingerprints = tuple(ordered_video_window_fingerprint(window) for window in windows)
    if actual_fingerprints != expected_scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_ORDER_OR_IDENTITY_MISMATCH")
    frame_ids = tuple(frame.frame_id for window in windows for frame in window.frames)
    if frame_ids != expected_scope.prepared_frame_ids:
        raise OrdinaryV2BuildDenied("FIXTURE_PREPARED_FRAME_SET_MISMATCH")
    if len(windows) > expected_scope.max_encoded_inputs or expected_scope.max_model_loads != 1:
        raise OrdinaryV2BuildDenied("FIXTURE_SIGNED_BUDGET_INVALID")

    started = time.monotonic()
    observed = {"rss_bytes": 0, "mps_driver_bytes": None, "temp_bytes": 0}
    constructor_invocations = 0
    encoded_input_debits = 0

    def sample_budget(paths=None, *, include_mps=True):
        if time.monotonic() - started >= expected_scope.max_wall_clock_seconds:
            raise OrdinaryV2BuildDenied("BUILD_DEADLINE_EXCEEDED")
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        rss_bytes = rss if sys.platform == "darwin" else rss * 1024
        observed["rss_bytes"] = max(observed["rss_bytes"], rss_bytes)
        if include_mps and not test_fixture:
            budget_torch = torch_module
            if budget_torch is None:
                import torch as budget_torch
            try:
                mps_bytes = int(budget_torch.mps.driver_allocated_memory())
            except Exception as exc:
                raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_UNAVAILABLE") from exc
            if mps_bytes < 0:
                raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_INVALID")
            prior = observed["mps_driver_bytes"] or 0
            observed["mps_driver_bytes"] = max(prior, mps_bytes)
        if paths is not None:
            temp_bytes = 0
            for output in paths.root.rglob("*"):
                info = output.lstat()
                if stat.S_ISLNK(info.st_mode):
                    raise OrdinaryV2BuildDenied("BUILD_OUTPUT_SYMLINK_REFUSED")
                if stat.S_ISREG(info.st_mode):
                    temp_bytes += info.st_size
            observed["temp_bytes"] = max(observed["temp_bytes"], temp_bytes)
        if (observed["rss_bytes"] > expected_scope.max_rss_bytes
                or (observed["mps_driver_bytes"] is not None
                    and observed["mps_driver_bytes"] > expected_scope.max_mps_driver_bytes)
                or observed["temp_bytes"] > expected_scope.max_temp_bytes):
            raise OrdinaryV2BuildDenied("BUILD_RESOURCE_CEILING_EXCEEDED")

    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    scope_factory = _ordinary_v2_build_test_scope if test_fixture else ordinary_v2_build_loader_scope

    def before_physical_constructor():
        nonlocal constructor_invocations
        constructor_invocations += 1

    # Validate process-owned limits before entering A4, which owns MPS init.
    sample_budget(paths, include_mps=False)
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
    sample_budget()
    if type(video_runtime) is not CheckedRealEG2Runtime or video_runtime.profile.representation_kind != "VIDEO_WINDOW":
        raise OrdinaryV2BuildDenied("FIXTURE_VIDEO_RUNTIME_NOT_CONTROLLED")

    if test_fixture:
        # Keep image payloads synthetic while traversing the genuine shared loader.
        def fixture_encoder(values):
            submitted = tuple(values)
            vectors = np.zeros((len(submitted), video_runtime.profile.dimension), dtype=np.float32)
            vectors[:, 0] = 1.0
            return VideoEmbeddingBatch(
                vectors,
                tuple(ProcessorReceipt(
                    ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
                    tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
                    "preflight", None, None,
                ) for window in submitted),
            )

        video_runtime = replace(video_runtime, video_encoder=fixture_encoder)
    from .eg2_candidate_identity import (
        _validate_ordinary_v2_build_binding_for_test, validate_ordinary_v2_build_binding,
    )
    validate_binding = (_validate_ordinary_v2_build_binding_for_test if test_fixture
                        else validate_ordinary_v2_build_binding)
    with open_video_revision(paths, workload, create=True) as store:
        with VideoBuildSession(store) as build_session:
            ordinal = 0
            while ordinal < len(windows):
                sample_budget(paths)
                validate_binding(
                    binding, expected_digest=binding.sha256, expected_values=expected_scope.to_dict(),
                    release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
                )
                chunk = _next_encoded_chunk(
                    windows, ordinal, expected_scope.max_encoded_inputs - encoded_input_debits
                )
                # Debit before invocation. A failed encode remains an attempted input.
                encoded_input_debits += len(chunk)
                batch = video_runtime.encode_video_windows(chunk)
                sample_budget(paths)
                validate_binding(
                    binding, expected_digest=binding.sha256, expected_values=expected_scope.to_dict(),
                    release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
                )
                _stage_encoded_chunk(
                    build_session, chunk, batch, workload.expected_coverage[ordinal:ordinal + len(chunk)]
                )
                ordinal += len(chunk)
                sample_budget(paths)
            build_session.flush()
        sample_budget(paths)
        validate_binding(
            binding, expected_digest=binding.sha256, expected_values=expected_scope.to_dict(),
            release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, workload)
    sample_budget(paths)
    validate_binding(
        binding, expected_digest=binding.sha256, expected_values=expected_scope.to_dict(),
        release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
    )
    inventory = _streaming_revision_inventory(paths)
    output_inventory_sha256 = hashlib.sha256(canonical_bytes(inventory)).hexdigest()
    reservation_raw = Path(reservation.record_path).read_bytes()
    claim_raw = Path(reservation.record_path).with_name(
        reservation.reservation_id + ".constructor-claim.json"
    ).read_bytes()
    sample_budget(paths)
    temp_bytes = observed["temp_bytes"]
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping({
        "schema_id": "vip07.ordinary-v2-build-evidence.v1",
        "classification": "TEST_ONLY_NONQUALIFYING" if test_fixture else "OPERATIONAL",
        "release_sha256": release.release_sha256,
        "source_rights_sha256": expected_scope.source_rights_grant_sha256,
        "source_rights_trust_config_sha256": release._source_rights.trust_config_sha256,
        "source_rights_trust_status_sha256": release._source_rights.status_sha256,
        "source_id": expected_scope.source_id,
        "source_revision": expected_scope.source_revision,
        "build_trust_config_sha256": release.trust_config_sha256,
        "build_trust_status_sha256": release.status_sha256,
        "attempt_id": expected_scope.attempt_id,
        "derived_reservation_id": reservation.reservation_id,
        "signed_reservation_id": expected_scope.reservation_id,
        "reservation_record_sha256": hashlib.sha256(reservation_raw).hexdigest(),
        "constructor_claim_sha256": hashlib.sha256(claim_raw).hexdigest(),
        "precall_binding_sha256": binding.sha256,
        "workload_sha256": expected_scope.workload_sha256,
        "window_fingerprints": list(actual_fingerprints),
        "prepared_frame_ids": list(frame_ids),
        "pts_timebase_evidence_sha256": expected_scope.pts_timebase_evidence_sha256,
        "application_commit": expected_scope.application_commit,
        "application_tree": expected_scope.application_tree,
        "implementation_digests": dict(expected_scope.implementation_digests),
        "model_revision": expected_scope.model_revision,
        "model_inventory_sha256": expected_scope.model_inventory_sha256,
        "weights_sha256": expected_scope.weights_sha256,
        "processor_digest": expected_scope.processor_digest,
        "runtime_lock_sha256": expected_scope.runtime_lock_sha256,
        "package_set_sha256": expected_scope.package_set_sha256,
        "effective_modality_config_sha256": expected_scope.effective_modality_config_sha256,
        "point_profile_fingerprint": expected_scope.point_profile_fingerprint,
        "video_profile_fingerprint": expected_scope.video_profile_fingerprint,
        "encoded_input_count": encoded_input_debits, "constructor_count": constructor_invocations,
        "resource_observations": {**observed, "temp_bytes": temp_bytes},
        "resource_ceilings": {name: getattr(expected_scope, name) for name in (
            "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
            "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
        )},
        "terminal_disposition": "SUCCEEDED", "output_root": str(index_root),
        "generation_id": workload.video_generation_id, "revision_id": workload.video_revision_id,
        "output_inventory_sha256": output_inventory_sha256,
        "seal_raw_sha256": inventory["seal"],
    })
    receipt = OrdinaryV2BuildReceipt(
        workload.video_generation_id, workload.video_revision_id, expected_scope.attempt_id,
        expected_scope.reservation_id, reservation.record_sha256, expected_scope.workload_sha256,
        actual_fingerprints, seal, evidence.sha256, test_fixture,
    )
    return _OrdinaryV2BuildWorkerResult(receipt, evidence, paths, workload, binding)


def _publish_supervised_build_success(
    result: _OrdinaryV2BuildWorkerResult, *, expected_scope: object, source_rights: object,
    release: object, reservation: object, binding_sha256: str,
) -> OrdinaryV2BuildReceipt:
    """Inspect worker output before the parent publishes the sole success record."""
    if (type(result) is not _OrdinaryV2BuildWorkerResult
            or type(result.completion_evidence) is not OrdinaryV2BuildCompletionEvidence
            or result.completion_evidence.sha256 != result.receipt.build_evidence_sha256
            or result.completion_evidence.to_mapping()["terminal_disposition"] != "SUCCEEDED"):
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
        code = str(exc).split(":", 1)[0]
        if not code or not code.replace("_", "").isalnum() or not code.isupper():
            code = "BUILD_CHILD_REFUSED"
        reject(code[:128])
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
    if (type(reservation_id) is not str or len(reservation_id) != 64
            or any(char not in "0123456789abcdef" for char in reservation_id)
            or reservation_id != _reservation_identity(release)):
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
    if (reservation_record != expected or type(expected["reserved_at"]) is not str
            or record["reservation_record_sha256"] != hashlib.sha256(raw).hexdigest()):
        raise OrdinaryV2BuildDenied("BUILD_RESERVATION_RECORD_RECONCILIATION_FAILED")
    return OrdinaryV2BuildReservation(
        reservation_id, release.release_sha256, scope.attempt_id, expected["reserved_at"], False,
        _RESERVATION_SEAL, str(reservation_path), hashlib.sha256(raw).hexdigest(),
    )


def _validate_operational_completion_evidence(
    evidence: OrdinaryV2BuildCompletionEvidence, *, scope: object,
) -> None:
    """Check that a child observation accounts for exactly the signed BUILD budget."""
    record = evidence.to_mapping()
    observations = record["resource_observations"]
    ceilings = record["resource_ceilings"]
    if (record["classification"] != "OPERATIONAL" or record["terminal_disposition"] != "SUCCEEDED"
            or record["encoded_input_count"] != len(scope.window_fingerprints)
            or record["constructor_count"] != 1
            or record["window_fingerprints"] != list(scope.window_fingerprints)
            or record["prepared_frame_ids"] != list(scope.prepared_frame_ids)
            or ceilings != {name: getattr(scope, name) for name in _EVIDENCE_RESOURCE_CEILINGS}):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_ACCOUNTING_MISMATCH")
    for observation_name, ceiling_name in (
        ("rss_bytes", "max_rss_bytes"), ("mps_driver_bytes", "max_mps_driver_bytes"),
        ("temp_bytes", "max_temp_bytes"),
    ):
        observed = observations[observation_name]
        if type(observed) is not int or observed < 0 or observed > ceilings[ceiling_name]:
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
    from .ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    record = evidence.to_mapping()
    expected_classification = "TEST_ONLY_NONQUALIFYING" if release.test_only else "OPERATIONAL"
    if (type(evidence) is not OrdinaryV2BuildCompletionEvidence
            or record["classification"] != expected_classification
            or record["terminal_disposition"] != "SUCCEEDED"):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_CLASSIFICATION_INVALID")
    evidence_path = paths.root / "ordinary-build-evidence.json"
    # Same-filesystem staging beside the revision root leaves the sealed output
    # inventory closed while still allowing an atomic hard-link publication.
    pending_path = paths.root.parent / (
        f".{paths.root.name}.{reservation.reservation_id}.ordinary-build-evidence.pending"
    )
    fd = -1
    publication_link_attempted = False
    committed = False
    staged_info = None

    def rollback_completion_while_locked() -> None:
        if not publication_link_attempted or committed:
            return
        try:
            try:
                current = evidence_path.lstat()
            except FileNotFoundError:
                return
            if (staged_info is None or (current.st_dev, current.st_ino)
                    != (staged_info.st_dev, staged_info.st_ino) or not stat.S_ISREG(current.st_mode)):
                raise OSError("published completion inode cannot be proven to belong to this attempt")
            evidence_path.unlink()
            directory_fd = os.open(paths.root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                   | getattr(os, "O_NOFOLLOW", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError as rollback_exc:
            raise OrdinaryV2BuildDenied("BUILD_PUBLICATION_TERMINAL_UNCERTAIN") from rollback_exc

    try:
        with _bounded_build_output_lock(
            paths.lock, operation_deadline=operation_deadline,
            on_precommit_failure=rollback_completion_while_locked,
        ):
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            observed = inspect_sealed_ordinary_v2_build_output(
                paths, expected_scope=scope, independently_pinned_workload=workload_identity,
                source_rights_proof=source_rights, now_utc=datetime.now(timezone.utc),
                expected_build_evidence_sha256=evidence.sha256, build_release=release,
                reservation=reservation, binding_sha256=binding_sha256,
                provisional_build_evidence=evidence, output_lock_held=True,
            )
            if observed.output_inventory_sha256 != record["output_inventory_sha256"]:
                raise OrdinaryV2BuildDenied("BUILD_PARENT_OUTPUT_INVENTORY_MISMATCH")
            fd = os.open(
                pending_path, os.O_RDWR | os.O_CREAT | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600,
            )
            staged_info = os.fstat(fd)
            payload = evidence.to_bytes()
            with os.fdopen(fd, "wb", closefd=False) as output:
                output.write(payload)
                output.flush()
                os.fsync(fd)
            if os.fstat(fd).st_size != len(payload):
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_VERIFY_FAILED")
            os.lseek(fd, 0, os.SEEK_SET)
            staged = bytearray()
            while len(staged) < len(payload):
                chunk = os.read(fd, min(64 * 1024, len(payload) - len(staged)))
                if not chunk:
                    break
                staged.extend(chunk)
            if bytes(staged) != payload:
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_VERIFY_FAILED")
            named_info = pending_path.lstat()
            if ((staged_info.st_dev, staged_info.st_ino) != (named_info.st_dev, named_info.st_ino)
                    or not stat.S_ISREG(named_info.st_mode) or stat.S_ISLNK(named_info.st_mode)):
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_STAGING_CHANGED")
            # The staging file is outside paths.root; this second complete
            # observation proves that staging has not weakened the closed set.
            stable = inspect_sealed_ordinary_v2_build_output(
                paths, expected_scope=scope, independently_pinned_workload=workload_identity,
                source_rights_proof=source_rights, now_utc=datetime.now(timezone.utc),
                expected_build_evidence_sha256=evidence.sha256, build_release=release,
                reservation=reservation, binding_sha256=binding_sha256,
                provisional_build_evidence=evidence, output_lock_held=True,
            )
            if stable.output_inventory_sha256 != record["output_inventory_sha256"]:
                raise OrdinaryV2BuildDenied("BUILD_PARENT_OUTPUT_INVENTORY_MISMATCH")
            validate_final_authority()
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            publication_link_attempted = True
            try:
                os.link(pending_path, evidence_path, follow_symlinks=False)
            except OSError as exc:
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_PUBLICATION_REFUSED") from exc
            linked_by_parent = True
            published_info = evidence_path.lstat()
            if ((published_info.st_dev, published_info.st_ino) != (staged_info.st_dev, staged_info.st_ino)
                    or not stat.S_ISREG(published_info.st_mode) or stat.S_ISLNK(published_info.st_mode)):
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_PUBLICATION_VERIFY_FAILED")
            output_dir_fd = os.open(paths.root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                    | getattr(os, "O_NOFOLLOW", 0))
            try:
                os.fsync(output_dir_fd)
            finally:
                os.close(output_dir_fd)
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            persisted = inspect_sealed_ordinary_v2_build_output(
                paths, expected_scope=scope, independently_pinned_workload=workload_identity,
                source_rights_proof=source_rights, now_utc=datetime.now(timezone.utc),
                expected_build_evidence_sha256=evidence.sha256, build_release=release,
                reservation=reservation, binding_sha256=binding_sha256, output_lock_held=True,
            )
            if persisted.provenance_disposition != "RECONCILED":
                raise OrdinaryV2BuildDenied("BUILD_COMPLETION_RECONCILIATION_FAILED")
            validate_final_authority()
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            pending_path.unlink()
            pending_dir_fd = os.open(paths.root.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                     | getattr(os, "O_NOFOLLOW", 0))
            try:
                os.fsync(pending_dir_fd)
            finally:
                os.close(pending_dir_fd)
            validate_final_authority()
            _require_build_publication_window(
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                now_utc=datetime.now(timezone.utc),
            )
            committed = True
            return persisted
    finally:
        if fd >= 0 and not committed:
            try:
                current = pending_path.lstat()
                if (staged_info is not None
                        and (current.st_dev, current.st_ino) == (staged_info.st_dev, staged_info.st_ino)
                        and stat.S_ISREG(current.st_mode)):
                    pending_path.unlink()
                    parent_fd = os.open(paths.root.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                        | getattr(os, "O_NOFOLLOW", 0))
                    try:
                        os.fsync(parent_fd)
                    finally:
                        os.close(parent_fd)
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise OrdinaryV2BuildDenied("BUILD_PUBLICATION_TERMINAL_UNCERTAIN") from exc
        if fd >= 0:
            os.close(fd)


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


def _parent_reconcile_and_publish_build_with_helper_budget(
    *, config: OrdinaryV2BuildStartupConfig, provisional: MappingProxyType,
    operation_deadline: float,
) -> OrdinaryV2BuildReceipt:
    """Reverify terminal output and authority; publish operational success only in the parent."""
    import base64
    from persistent_local_index.video_persistence import build_video_identity, video_revision_paths
    from .eg2_candidate_identity import OrdinaryV2BuildPrecallBinding, validate_ordinary_v2_build_binding
    from .ordinary_v2_build_authority import require_production_ordinary_v2_build_release

    try:
        encoded = provisional["completion_evidence_b64"]
        raw = base64.b64decode(encoded, validate=True)
        value = _parse_canonical_mapping(raw, max_bytes=36 * 1024, label="BUILD_CHILD_EVIDENCE")
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(value)
    except Exception as exc:
        raise OrdinaryV2BuildDenied("BUILD_CHILD_EVIDENCE_INVALID") from exc
    record = evidence.to_mapping()
    if (record["classification"] != "OPERATIONAL" or record["terminal_disposition"] != "SUCCEEDED"
            or record["attempt_id"] != provisional["attempt_id"]
            or record["generation_id"] != provisional["generation_id"]
            or record["revision_id"] != provisional["revision_id"]):
        raise OrdinaryV2BuildDenied("BUILD_CHILD_RESULT_IDENTITY_MISMATCH")
    now = datetime.now(timezone.utc)
    rights, release = _reconstruct_ordinary_v2_build_authority_from_startup(
        config, now_utc=now, operation_deadline=operation_deadline,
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
    if (record["release_sha256"] != release.release_sha256
            or record["source_rights_sha256"] != rights.envelope_sha256
            or record["workload_sha256"] != scope.workload_sha256
            or record["window_fingerprints"] != list(scope.window_fingerprints)
            or record["prepared_frame_ids"] != list(scope.prepared_frame_ids)
            or record["pts_timebase_evidence_sha256"] != scope.pts_timebase_evidence_sha256
            or record["resource_ceilings"] != {name: getattr(scope, name) for name in _EVIDENCE_RESOURCE_CEILINGS}
            or record["encoded_input_count"] != len(scope.window_fingerprints)
            or record["constructor_count"] != 1):
        raise OrdinaryV2BuildDenied("BUILD_COMPLETION_EXPECTATION_MISMATCH")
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
    if ((identity.video_generation_id, identity.video_revision_id)
            != (scope.generation_id, scope.revision_id)):
        raise OrdinaryV2BuildDenied("BUILD_PARENT_WORKLOAD_IDENTITY_MISMATCH")
    reservation = _validated_persisted_reservation(release=release, evidence=evidence)
    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    if binding.sha256 != record["precall_binding_sha256"]:
        raise OrdinaryV2BuildDenied("BUILD_PARENT_BINDING_RECONCILIATION_FAILED")
    paths = video_revision_paths(Path(config.value["output"]["index_root"]), identity.video_generation_id,
                                 identity.video_revision_id)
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
    claim_path = Path(reservation.record_path).with_name(
        reservation.reservation_id + ".constructor-claim.json",
    )
    claim_raw = _read_pinned_build_file(
        claim_path, expected_sha256=record["constructor_claim_sha256"], max_bytes=16 * 1024,
    )
    check_parent_window()
    claim = _parse_canonical_mapping(claim_raw, max_bytes=16 * 1024, label="BUILD_CONSTRUCTOR_CLAIM")
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id, "release_sha256": release.release_sha256,
        "attempt_id": scope.attempt_id, "binding_sha256": binding.sha256,
        "claimed_at": claim.get("claimed_at"), "test_only": False,
    }
    if (claim != expected_claim or type(expected_claim["claimed_at"]) is not str
            or record["constructor_claim_sha256"] != hashlib.sha256(claim_raw).hexdigest()):
        raise OrdinaryV2BuildDenied("BUILD_CONSTRUCTOR_CLAIM_RECONCILIATION_FAILED")
    check_parent_window()
    validate_ordinary_v2_build_binding(
        binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
        release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
    )
    def validate_final_authority() -> None:
        validate_ordinary_v2_build_binding(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
        )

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
    if (type(startup_config) is not OrdinaryV2BuildStartupConfig
            or startup_config._seal is not _STARTUP_CONFIG_SEAL
            or hashlib.sha256(startup_config.to_bytes()).hexdigest() != startup_config.sha256):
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


def _tighten_build_operation_deadline(
    *, operation_started: float, current_deadline: float, monotonic_now: float,
    max_wall_clock_seconds: int, authority_expiry: datetime, now_utc: datetime,
) -> float:
    """Tighten the entry-time deadline without restarting the signed budget after preflight."""
    if (not isinstance(authority_expiry, datetime) or not isinstance(now_utc, datetime)
            or authority_expiry.tzinfo is None or now_utc.tzinfo is None
            or type(max_wall_clock_seconds) is not int or max_wall_clock_seconds <= 0):
        raise OrdinaryV2BuildDenied("BUILD_DEADLINE_INPUT_INVALID")
    expiry_remaining = (authority_expiry - now_utc).total_seconds()
    return min(current_deadline, operation_started + max_wall_clock_seconds,
               monotonic_now + expiry_remaining)


def _require_build_publication_window(*, operation_deadline: float, authority_expiry: datetime,
                                      now_utc: datetime) -> None:
    """Final fail-closed decision immediately before completion becomes visible."""
    if (not isinstance(authority_expiry, datetime) or authority_expiry.tzinfo is None
            or not isinstance(now_utc, datetime) or now_utc.tzinfo is None
            or time.monotonic() >= operation_deadline or now_utc >= authority_expiry):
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

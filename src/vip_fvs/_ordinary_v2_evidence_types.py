"""Shared types, constants, and canonical helpers for ordinary V2 output evidence."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
from pathlib import Path
import stat
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes


_OBSERVATION_SEAL = object()
_PERSONAL_LOCAL_OBSERVATION_SEAL = object()
_EXPECTED_FILES = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json", "staging",
})
_CORE_ARTIFACT_FILES = (
    "manifest.json", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json",
)
_CEILING_FIELDS = (
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_OBSERVATION_CEILING_PAIRS = (
    ("rss_bytes", "max_rss_bytes"),
    ("mps_driver_bytes", "max_mps_driver_bytes"),
    ("temp_bytes", "max_temp_bytes"),
)
_MODEL_SCOPE_FIELDS = (
    "model_revision", "model_inventory_sha256", "weights_sha256",
    "processor_digest", "runtime_lock_sha256", "package_set_sha256",
    "effective_modality_config_sha256", "point_profile_fingerprint",
    "video_profile_fingerprint",
)
_HEX_CHARS = frozenset("0123456789abcdef")
_SEAL_RECEIPT_DOMAIN_PREFIX = b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00"


class OrdinaryV2OutputInspectionDenied(ValueError):
    """The sealed output could not be reconciled to independent expectations."""


def _parse_canonical(raw: bytes) -> object:
    value = json.loads(raw.decode("utf-8", "strict"))
    if canonical_bytes(value) != raw:
        raise ValueError("noncanonical JSON")
    return value


def _is_hex64(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return all(ch in _HEX_CHARS for ch in value)


def _is_aware_datetime(value: object) -> bool:
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _expected_resource_ceilings(expected_scope: object) -> dict[str, object]:
    return {name: getattr(expected_scope, name) for name in _CEILING_FIELDS}


@dataclass(frozen=True)
class ObservedOrdinaryV2BuildOutput:
    generation_id: str
    revision_id: str
    expected_attempt_id: str
    expected_signed_reservation_id: str
    expected_workload_sha256: str
    artifact_inventory: Mapping[str, str]
    output_inventory_sha256: str
    seal_sha256: str
    immutable_manifest_sha256: str
    logical_records_sha256: str
    coverage_state: str
    test_only: bool
    semantic_quality: str = "NOT_OBSERVED"
    provenance_disposition: str = "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _OBSERVATION_SEAL:
            raise TypeError("ordinary V2 output observations are inspector-issued")


@dataclass(frozen=True)
class ObservedPersonalLocalOutput:
    attempt_id: str
    workload_manifest_sha256: str
    source_identity: str
    source_revision_id: str
    source_sha256: str
    generation_id: str
    revision_id: str
    artifact_inventory: Mapping[str, str]
    artifact_inventory_sha256: str
    seal_sha256: str
    temporal_binding_sha256: str
    persisted_window_count: int
    _payload_sha256: str = field(default="", repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        payload = {
            "attempt_id": self.attempt_id,
            "workload_manifest_sha256": self.workload_manifest_sha256,
            "source_identity": self.source_identity,
            "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256,
            "generation_id": self.generation_id,
            "revision_id": self.revision_id,
            "artifact_inventory": dict(self.artifact_inventory),
            "artifact_inventory_sha256": self.artifact_inventory_sha256,
            "seal_sha256": self.seal_sha256,
            "temporal_binding_sha256": self.temporal_binding_sha256,
            "persisted_window_count": self.persisted_window_count,
        }
        from persistent_local_index.video_persistence import canonical_json_bytes
        expected = hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
        if self._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL or self._payload_sha256 != expected:
            raise TypeError("Personal Local output observations are inspector-issued")
        object.__setattr__(self, "artifact_inventory", MappingProxyType(dict(self.artifact_inventory)))


@dataclass(frozen=True)
class _PersonalLocalAuthorityBundle:
    startup: Any
    preview: Any
    consent: Any
    attempt_id: str
    expected_startup_sha256: str
    expected_preview_sha256: str
    expected_consent_sha256: str
    expected_attempt_sha256: str


@dataclass(frozen=True)
class _PersistentReadRequest:
    paths: Any
    generation_id: str
    revision_id: str
    completion_raw: bytes
    expected_completion_sha256: str
    expected_artifact_inventory_sha256: str
    startup_raw: bytes
    expected_startup_sha256: str
    attempt_id: str
    expected_reservation_sha256: str
    aggregate_read_bounds: Any


@dataclass(frozen=True)
class _OrdinaryBuildEvidenceExpectations:
    expected_build_evidence_sha256: str | None
    build_release: Any
    reservation: Any
    binding_sha256: str | None
    provisional_build_evidence: Any
    output_lock_held: bool


@dataclass(frozen=True)
class _OrdinaryInspectionContext:
    paths: Any
    expected_scope: Any
    identity: Any
    source_rights_proof: Any
    ev: _OrdinaryBuildEvidenceExpectations


def _require_safe_empty_staging(staging_path: Path, error_code: str) -> None:
    staging_info = staging_path.lstat()
    if not stat.S_ISDIR(staging_info.st_mode) or staging_path.is_symlink():
        raise OrdinaryV2OutputInspectionDenied(error_code)
    if any(staging_path.iterdir()):
        raise OrdinaryV2OutputInspectionDenied(error_code)


def _compute_personal_local_inventory(payloads: Mapping[str, bytes]) -> tuple[dict[str, str], str]:
    from persistent_local_index.video_persistence import canonical_json_bytes
    inventory = {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "committed_mirror": hashlib.sha256(payloads["committed-mirror.json"]).hexdigest(),
        "finalization_intent": hashlib.sha256(payloads["finalization-intent.json"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }
    return inventory, hashlib.sha256(canonical_json_bytes(inventory)).hexdigest()


def _build_observed_personal_local_output(values: Mapping[str, Any]) -> ObservedPersonalLocalOutput:
    from persistent_local_index.video_persistence import canonical_json_bytes
    payload_sha = hashlib.sha256(canonical_json_bytes(dict(values))).hexdigest()
    return ObservedPersonalLocalOutput(
        **values, _payload_sha256=payload_sha, _seal=_PERSONAL_LOCAL_OBSERVATION_SEAL,
    )


def _compute_ordinary_artifact_inventory(payloads: Mapping[str, bytes]) -> dict[str, str]:
    return {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }

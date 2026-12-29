"""Domain constants, field contracts, and canonical JSON helpers for video persistence."""

from __future__ import annotations

import hashlib
import uuid
import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any
from types import MappingProxyType

_VIDEO_SPACE_DOMAIN = b"VIP07:VIDEO-SPACE:v1\x00"

_VIDEO_POLICY_DOMAIN = b"VIP07:VIDEO-POLICY:v1\x00"

_VIDEO_GENERATION_DOMAIN = b"VIP07:VIDEO-GENERATION:v1\x00"

_VIDEO_INVENTORY_DOMAIN = b"VIP07:VIDEO-INVENTORY:v1\x00"

_VIDEO_EXPECTED_DOMAIN = b"VIP07:VIDEO-EXPECTED-COVERAGE:v1\x00"

_VIDEO_MANIFEST_DOMAIN = b"VIP07:VIDEO-MANIFEST:v1\x00"

_VIDEO_TEMPORAL_BINDING_DOMAIN = b"VIP07:VIDEO-TEMPORAL-BINDING:v1\x00"

_VIDEO_PROCESSOR_RECEIPT_DOMAIN = b"VIP07:VIDEO-PROCESSOR-RECEIPT:v1\x00"

_VIDEO_WINDOW_VECTOR_DOMAIN = b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00"

_VIDEO_WINDOW_METADATA_DOMAIN = b"VIP07:VIDEO-WINDOW-METADATA:v1\x00"

_VIDEO_LOGICAL_RECORDS_DOMAIN = b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00"

_VIDEO_SEAL_RECEIPT_DOMAIN = b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00"

_VIDEO_ADMISSION_RECEIPT_DOMAIN = b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00"

_PILOT_ADMISSION_RECEIPT_DOMAIN = b"VIP07:PILOT-VIDEO-ADMISSION-RECEIPT:v1\x00"

_ACTUAL_PILOT_ADMISSION_RECEIPT_DOMAIN = b"VIP07:ACTUAL-PILOT-VIDEO-ADMISSION-RECEIPT:v1\x00"

_EXECUTION_OUTPUT_EVIDENCE_DOMAIN = b"VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1\x00"

_AUTHENTICATED_SNAPSHOT_DOMAIN = b"VIP07:AUTHENTICATED-VIDEO-SNAPSHOT:v1\x00"

_D01_FINGERPRINT = "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176"

_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")

_I64_MIN = -(2**63)

_I64_MAX = 2**63 - 1

_SPACE_FIELDS = (
    "schema_id", "model_identity", "processor_identity", "representation_kind",
    "encoder_contract_id", "d01_fingerprint", "dimension", "dtype",
    "normalization_tolerance",
)

_POLICY_FIELDS = (
    "schema_id", "window_construction_id", "sampling_policy_id",
    "sampling_policy_version", "preprocessing_id", "stream_selection_policy_id",
    "source_time_policy_id",
)

_INVENTORY_FIELDS = (
    "inventory_ordinal", "occurrence_id", "source_revision_id", "source_sha256",
    "authorization_ref",
)

_EXPECTED_FIELDS = (
    "expected_ordinal", "window_fingerprint", "source_sha256", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "construction_id", "sampling_policy_id", "sampling_policy_version",
    "occurrence_bindings",
)

_WINDOW_METADATA_COORD_FIELDS = (
    "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
    "timebase_num", "timebase_den", "construction_id", "sampling_policy_id",
    "sampling_policy_version",
)

_BINDING_FIELDS = (
    "occurrence_id", "source_revision_id", "authorization_ref",
    "temporal_binding_sha256",
)

_GENERATION_FIELDS = (
    "schema_id", "video_space_id", "video_policy_id", "runtime_identity",
    "qualification_mode", "video_storage_schema_version",
    "processor_receipt_schema_id", "seal_receipt_schema_id",
    "admission_receipt_schema_id", "declared_inventory_sha256",
    "expected_coverage_sha256",
)

_TEMPORAL_BINDING_INPUT_FIELDS = (
    "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256",
    "authorization_ref", "stream_index", "start_pts", "end_pts_exclusive",
    "timebase_num", "timebase_den",
)

_SEAL_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "space_id", "policy_id",
    "d01_fingerprint", "declared_inventory_sha256", "expected_coverage_sha256",
    "immutable_manifest_sha256", "logical_records_sha256", "sqlite_file_sha256",
    "vector_file_sha256", "vector_dimension", "vector_dtype",
    "normalization_tolerance", "committed_window_count", "committed_vector_bytes",
    "coverage_state", "qualification_mode",
})

_PROCESSOR_RECEIPT_FIELDS = frozenset({
    "schema_id", "window_fingerprint", "frame_ids", "decoded_input_sha256s",
    "retained_frame_count", "output_frame_ids", "evidence_scope",
    "processor_tensor_sha256", "model_consumed_tensor_sha256",
})

_EXPECTED_REVISION_TABLES = frozenset({
    "video_generation_state", "video_source_inventory", "video_expected_windows",
    "video_expected_occurrences", "video_execution_outcomes", "video_windows",
    "video_window_frames", "video_window_occurrences", "video_processor_receipts",
})

_VALID_QUALIFICATION_MODES = frozenset({"SYNTHETIC", "REAL_EG2", "PERSONAL_LOCAL"})

_VALID_ADMISSION_SCHEMA_IDS = frozenset({
    "vip07.video-admission-receipt.v1",
    "vip07.video-admission-receipt.v2",
})

_SYNTHETIC_FIXTURE_SPACE = {
    "schema_id": "vip07.video-space.v1",
    "model_identity": "synthetic-model-v1",
    "processor_identity": "synthetic-processor-v1",
    "representation_kind": "VIDEO_WINDOW",
    "encoder_contract_id": "synthetic-encoder-v1",
    "d01_fingerprint": _D01_FINGERPRINT,
    "dimension": 2,
    "dtype": "<f4",
    "normalization_tolerance": 1e-6,
}

_SYNTHETIC_FIXTURE_POLICY = {
    "schema_id": "vip07.video-policy.v1",
    "window_construction_id": "synthetic-window-v1",
    "sampling_policy_id": "synthetic-sampling-v1",
    "sampling_policy_version": 1,
    "preprocessing_id": "synthetic-preprocess-v1",
    "stream_selection_policy_id": "synthetic-stream-v1",
    "source_time_policy_id": "source-pts-v1",
}


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_sha256_str(value: object) -> bool:
    return type(value) is str and _SHA256_RE.fullmatch(value) is not None


def _is_string_list(value: object) -> bool:
    if type(value) is not list:
        return False
    return all(type(item) is str for item in value)


def _validate_json_mapping(value: Mapping[object, object]) -> None:
    if any(type(key) is not str for key in value):
        raise ValueError("JSON_OBJECT_KEYS_MUST_BE_STRINGS")
    for item in value.values():
        _validate_json_value(item)


def _validate_json_float(value: float) -> None:
    if not math.isfinite(value):
        raise ValueError("NONFINITE_JSON_NUMBER")


def _validate_json_value(value: object) -> None:
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        _validate_json_float(value)
        return
    if isinstance(value, Mapping):
        _validate_json_mapping(value)
        return
    if type(value) in (list, tuple):
        for item in value:
            _validate_json_value(item)
        return
    raise ValueError("JSON_VALUE_TYPE_UNSUPPORTED")


def canonical_json_bytes(value: object) -> bytes:
    """Serialize a JSON value using the frozen UTF-8 canonical encoding."""
    try:
        _validate_json_value(value)
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("CANONICAL_JSON_VALUE_INVALID") from exc


def _detached_json_value(value: object) -> object:
    """Detach recursive containers only for video identity projection."""
    if isinstance(value, Mapping):
        return {key: _detached_json_value(item) for key, item in value.items()}
    if type(value) in (list, tuple):
        return [_detached_json_value(item) for item in value]
    return value


def _unique_json_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _reject_nonfinite_json_constant(_token: str) -> object:
    raise ValueError("NONFINITE_JSON_NUMBER")


def parse_canonical_json(raw: bytes) -> dict[str, object]:
    """Parse one canonical JSON object, refusing duplicate keys and byte drift."""
    if type(raw) is not bytes:
        raise ValueError("CANONICAL_JSON_BYTES_REQUIRED")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_json_pairs,
            parse_constant=_reject_nonfinite_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("CANONICAL_JSON_PARSE_FAILED") from exc
    if type(value) is not dict or canonical_json_bytes(value) != raw:
        raise ValueError("CANONICAL_JSON_BYTES_MISMATCH")
    return value


def _domain_sha(domain: bytes, payload: bytes) -> str:
    return hashlib.sha256(domain + payload).hexdigest()


def _require_uuid4_string(value: object, error_code: str) -> str:
    if type(value) is not str:
        raise ValueError(error_code)
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError) as exc:
        raise ValueError(error_code) from exc
    if parsed.version != 4 or str(parsed) != value:
        raise ValueError(error_code)
    return value


def _require_digest(value: object, label: str) -> str:
    if not _is_sha256_str(value):
        raise ValueError(f"{label}_INVALID")
    assert isinstance(value, str)
    return value


def _require_i64(value: object, label: str, *, minimum: int = _I64_MIN) -> int:
    if type(value) is not int or not (minimum <= value <= _I64_MAX):
        raise ValueError(f"{label}_OUT_OF_SQLITE_RANGE")
    return value


def _exact_object(
    value: Mapping[str, object],
    fields: Sequence[str],
    label: str,
) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) != set(fields):
        raise ValueError(f"{label}_FIELDS_INVALID")
    copied = {field_name: value[field_name] for field_name in fields}
    canonical_json_bytes(copied)
    return copied


_ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "operational_authorization",
    "runtime_representation_identity_sha256", "source_window_authorization_sha256",
    "output_evidence_sha256", "observed_index_representation_sha256",
    "observed_inventory_coverage_sha256", "execution_output_evidence_sha256",
    "artifact_inventory", "seal_receipt_sha256", "immutable_manifest_sha256",
    "logical_records_sha256", "coverage_state", "decision",
})

_ORDINARY_V2_ADMISSION_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "owner_manifest_sha256", "source_id",
    "source_revision", "source_rights_grant_sha256", "source_rights_issuer_ref",
    "source_rights_issuer_fingerprint", "source_rights_trust_config_sha256",
    "source_rights_trust_status_sha256", "output_attestation_sha256",
    "output_issuer_ref", "output_issuer_fingerprint", "output_trust_config_sha256",
    "output_trust_status_sha256", "representation_version",
    "effective_modality_config_sha256", "profile_fingerprint", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest",
    "runtime_lock_sha256", "package_set_sha256", "index_root_id",
    "vector_inventory_sha256", "output_inventory_sha256", "artifact_inventory",
    "seal_receipt_sha256", "immutable_manifest_sha256", "logical_records_sha256",
    "coverage_state", "decision",
})

_ACTUAL_PILOT_AUTHORITY_FIELDS = frozenset({
    "authorization_digest", "authorization_ref", "execution_identity_sha256",
    "build_authority_sha256", "source_window_authorization_sha256",
    "runtime_representation_identity_sha256", "output_evidence_sha256",
})

_BASE_ADMISSION_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "seal_receipt_sha256",
    "immutable_manifest_sha256", "logical_records_sha256", "coverage_state",
    "decision", "trusted_authorization_ref",
})

_PILOT_ADMISSION_RECEIPT_FIELDS = _BASE_ADMISSION_RECEIPT_FIELDS | {
    "build_authority_sha256", "artifact_inventory",
}

_REAL_EG2_EXTRA_ADMISSION_FIELDS = frozenset({
    "qualification_mode", "profile_fingerprint", "qualification_receipt_sha256",
})

_MANIFEST_TOP_LEVEL_FIELDS = frozenset({
    "schema_id", "video_generation_id", "video_revision_id",
    "video_space_id", "video_policy_id", "space", "policy", "generation",
})


def _freeze_json_value(value: object) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_json_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json_value(item) for item in value)
    return value

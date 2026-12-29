"""Synthetic ordered-video persistence, isolated from historical image storage."""
from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time
from types import MappingProxyType
from typing import TYPE_CHECKING, Any
import uuid

import numpy as np

if TYPE_CHECKING:
    from vip_fvs.ordinary_v2_admission import VerifiedOrdinaryV2AdmissionCapability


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


def observed_pilot_artifact_identities(
    *,
    runtime_identity: str,
    space: Mapping[str, object],
    policy: Mapping[str, object],
    declared_inventory: Sequence[Mapping[str, object]],
    expected_coverage: Sequence[Mapping[str, object]],
    seal: Mapping[str, object],
    artifact_inventory: Mapping[str, str],
) -> dict[str, str]:
    """Compute observed persisted identities without aliasing R239 authorization digests."""
    observed_index_representation = hashlib.sha256(canonical_json_bytes({
        "runtime_identity": runtime_identity,
        "space": dict(space),
        "policy": dict(policy),
    })).hexdigest()
    observed_inventory_coverage = hashlib.sha256(canonical_json_bytes({
        "declared_inventory": [_detached_json_value(item) for item in declared_inventory],
        "expected_coverage": [_detached_json_value(item) for item in expected_coverage],
    })).hexdigest()
    execution_output = _domain_sha(_EXECUTION_OUTPUT_EVIDENCE_DOMAIN, canonical_json_bytes({
        "observed_index_representation_sha256": observed_index_representation,
        "observed_inventory_coverage_sha256": observed_inventory_coverage,
        "generation_id": seal.get("generation_id"),
        "revision_id": seal.get("revision_id"),
        "immutable_manifest_sha256": seal.get("immutable_manifest_sha256"),
        "logical_records_sha256": seal.get("logical_records_sha256"),
        "artifact_inventory": dict(artifact_inventory),
    }))
    return {
        "observed_index_representation_sha256": observed_index_representation,
        "observed_inventory_coverage_sha256": observed_inventory_coverage,
        "execution_output_evidence_sha256": execution_output,
    }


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


@dataclass(frozen=True)
class VideoRevisionPaths:
    root: Path
    manifest: Path
    database: Path
    vectors: Path
    staging: Path
    lock: Path
    committed_mirror: Path
    finalization_intent: Path
    seal_receipt: Path
    admission_receipt: Path


def video_revision_paths(
    index_root: Path,
    video_generation_id: str,
    video_revision_id: str,
) -> VideoRevisionPaths:
    if not _is_sha256_str(video_generation_id):
        raise ValueError("VIDEO_GENERATION_ID_INVALID")
    _require_uuid4_string(video_revision_id, "VIDEO_REVISION_ID_INVALID")
    root = Path(index_root) / "video_generations" / video_generation_id / video_revision_id
    return VideoRevisionPaths(
        root=root,
        manifest=root / "manifest.json",
        database=root / "index.sqlite",
        vectors=root / "vectors.f32",
        staging=root / "staging",
        lock=root.parent / f".{video_revision_id}.writer.lock",
        committed_mirror=root / "committed-mirror.json",
        finalization_intent=root / "finalization-intent.json",
        seal_receipt=root / "seal-receipt.json",
        admission_receipt=root / "admission-receipt.json",
    )


def _synthetic_fixture_binding(
    fingerprint: str,
    source_sha: str,
    window_start_pts: int,
) -> dict[str, object]:
    binding: dict[str, object] = {
        "occurrence_id": "synthetic-occurrence-0",
        "source_revision_id": "synthetic-source-revision-0",
        "authorization_ref": "synthetic-authorization-0",
        "temporal_binding_sha256": "0" * 64,
    }
    if _I64_MIN <= window_start_pts < _I64_MAX - 1:
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=fingerprint,
            occurrence_id=binding["occurrence_id"],
            source_revision_id=binding["source_revision_id"],
            source_sha256=source_sha,
            authorization_ref=binding["authorization_ref"],
            stream_index=0,
            start_pts=window_start_pts,
            end_pts_exclusive=window_start_pts + 2,
            timebase_num=1,
            timebase_den=30,
        )
    return binding


@dataclass(frozen=True)
class VideoBuildSpec:
    space: Mapping[str, object]
    policy: Mapping[str, object]
    runtime_identity: str
    declared_inventory: tuple[Mapping[str, object], ...]
    expected_coverage: tuple[Mapping[str, object], ...]
    revision_id: str | None = None
    qualification_mode: str = "SYNTHETIC"
    video_storage_schema_version: int = 1
    processor_receipt_schema_id: str = "vip07.video-processor-receipt.v1"
    seal_receipt_schema_id: str = "vip07.video-seal-receipt.v1"
    admission_receipt_schema_id: str = "vip07.video-admission-receipt.v1"

    @classmethod
    def synthetic_fixture(cls, *, window_start_pts: int = 0) -> "VideoBuildSpec":
        from vip_fvs.eg2_runtime import (
            OrderedVideoFrame,
            OrderedVideoWindow,
            ordered_video_window_fingerprint,
        )

        source_sha, frame_sha = "a" * 64, "b" * 64
        window = OrderedVideoWindow(
            source_sha256=source_sha,
            stream_index=0,
            start_pts=window_start_pts,
            end_pts_exclusive=window_start_pts + 2,
            timebase_num=1,
            timebase_den=30,
            construction_id="synthetic-window-v1",
            sampling_policy_id="synthetic-sampling-v1",
            sampling_policy_version=1,
            frames=(OrderedVideoFrame("frame-0", window_start_pts, frame_sha, None),),
        )
        fingerprint = ordered_video_window_fingerprint(window)
        binding = _synthetic_fixture_binding(fingerprint, source_sha, window_start_pts)
        inventory_entry = {
            "inventory_ordinal": 0,
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "source_sha256": source_sha,
            "authorization_ref": binding["authorization_ref"],
        }
        coverage_entry = {
            "expected_ordinal": 0,
            "window_fingerprint": fingerprint,
            "source_sha256": source_sha,
            "stream_index": 0,
            "start_pts": window_start_pts,
            "end_pts_exclusive": window_start_pts + 2,
            "timebase_num": 1,
            "timebase_den": 30,
            "construction_id": "synthetic-window-v1",
            "sampling_policy_id": "synthetic-sampling-v1",
            "sampling_policy_version": 1,
            "occurrence_bindings": (binding,),
        }
        return cls(
            space=dict(_SYNTHETIC_FIXTURE_SPACE),
            policy=dict(_SYNTHETIC_FIXTURE_POLICY),
            runtime_identity="synthetic-runtime-v1",
            declared_inventory=(inventory_entry,),
            expected_coverage=(coverage_entry,),
            revision_id="123e4567-e89b-42d3-a456-426614174000",
        )


@dataclass(frozen=True)
class VideoIdentity:
    video_generation_id: str
    video_revision_id: str
    video_space_id: str
    video_policy_id: str
    declared_inventory_sha256: str
    expected_coverage_sha256: str
    immutable_manifest_sha256: str
    space: Mapping[str, object]
    policy: Mapping[str, object]
    generation: Mapping[str, object]
    manifest: Mapping[str, object]
    declared_inventory: tuple[Mapping[str, object], ...]
    expected_coverage: tuple[Mapping[str, object], ...]
    runtime_identity: str


def _require_digest(value: object, label: str) -> str:
    if not _is_sha256_str(value):
        raise ValueError(f"{label}_INVALID")
    assert isinstance(value, str)
    return value


def _ordinary_build_reservation_locators(root: Path, reservation_id: object) -> tuple[Path, Path]:
    """Validate the persisted identifier before deriving reservation paths."""
    checked_id = _require_digest(reservation_id, "ORDINARY_BUILD_RESERVATION_ID")
    return root / f"{checked_id}.json", root / f"{checked_id}.constructor-claim.json"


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


def _video_identity_expected_coverage(value: object) -> object:
    """Detach expected occurrence bindings at the VideoBuildSpec identity boundary."""
    if not isinstance(value, (tuple, list)) or not value:
        return value
    projected = []
    expected_field_set = set(_EXPECTED_FIELDS)
    for item in value:
        if not isinstance(item, Mapping) or set(item) != expected_field_set:
            projected.append(item)
            continue
        copied = {field_name: item[field_name] for field_name in _EXPECTED_FIELDS}
        copied["occurrence_bindings"] = _detached_json_value(copied["occurrence_bindings"])
        projected.append(copied)
    return tuple(projected)


def _minimum_for_coordinate_field(field_name: str) -> int:
    if field_name == "stream_index":
        return 0
    if field_name in ("start_pts", "end_pts_exclusive"):
        return _I64_MIN
    return 1


def temporal_binding_sha256(**binding: object) -> str:
    obj = _exact_object(binding, _TEMPORAL_BINDING_INPUT_FIELDS, "TEMPORAL_BINDING")
    for name in ("window_fingerprint", "source_sha256"):
        _require_digest(obj[name], name.upper())
    for name in ("stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
        _require_i64(obj[name], name.upper(), minimum=_minimum_for_coordinate_field(name))
    for name in ("occurrence_id", "source_revision_id", "authorization_ref"):
        if not _is_nonempty_str(obj[name]):
            raise ValueError(f"{name.upper()}_INVALID")
    return _domain_sha(_VIDEO_TEMPORAL_BINDING_DOMAIN, canonical_json_bytes(obj))


def _canonical_array(
    value: Sequence[Mapping[str, object]],
    fields: Sequence[str],
    label: str,
) -> tuple[dict[str, object], ...]:
    if not isinstance(value, (tuple, list)) or not value:
        raise ValueError(f"{label}_MUST_BE_NONEMPTY")
    result = tuple(_exact_object(item, fields, label) for item in value)
    ord_field = "inventory_ordinal" if fields is _INVENTORY_FIELDS else "expected_ordinal"
    for ordinal, entry in enumerate(result):
        if _require_i64(entry[ord_field], ord_field.upper(), minimum=0) != ordinal:
            raise ValueError(f"{label}_ORDINALS_NOT_DENSE")
    return result


def _window_matches_sampling_policy(
    window: Mapping[str, object],
    policy: Mapping[str, object],
) -> bool:
    if type(window["sampling_policy_version"]) is not int:
        return False
    expected_pairs = (
        (window["construction_id"], policy["window_construction_id"]),
        (window["sampling_policy_id"], policy["sampling_policy_id"]),
        (window["sampling_policy_version"], policy["sampling_policy_version"]),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _check_window_policy(
    window: Mapping[str, object],
    policy: Mapping[str, object],
    seen_fingerprints: set[str],
) -> None:
    fingerprint = str(window["window_fingerprint"])
    if fingerprint in seen_fingerprints:
        raise ValueError("EXPECTED_WINDOW_FINGERPRINT_DUPLICATE")
    seen_fingerprints.add(fingerprint)
    if not _window_matches_sampling_policy(window, policy):
        raise ValueError("EXPECTED_POLICY_VERSION_MISMATCH")


def _check_inventory_entry(entry: Mapping[str, object]) -> None:
    for key in ("occurrence_id", "source_revision_id", "authorization_ref"):
        if not _is_nonempty_str(entry[key]):
            raise ValueError(f"INVENTORY_{key.upper()}_INVALID")
    _require_digest(entry["source_sha256"], "INVENTORY_SOURCE_SHA256")


def _index_inventory(
    inventory: Sequence[dict[str, object]],
) -> dict[str, dict[str, object]]:
    by_occurrence: dict[str, dict[str, object]] = {}
    for entry in inventory:
        _check_inventory_entry(entry)
        occ_id = str(entry["occurrence_id"])
        if occ_id in by_occurrence:
            raise ValueError("DECLARED_OCCURRENCE_DUPLICATE")
        by_occurrence[occ_id] = entry
    return by_occurrence


def _is_valid_float32_vector_contract(space: Mapping[str, object]) -> bool:
    if space["dtype"] != "<f4":
        return False
    tol = space["normalization_tolerance"]
    return type(tol) is float and tol == 1e-6


def _check_video_space(space: Mapping[str, object]) -> None:
    for key in ("model_identity", "processor_identity", "encoder_contract_id"):
        if not _is_nonempty_str(space[key]):
            raise ValueError(f"{key.upper()}_REQUIRED")
    if space["d01_fingerprint"] != _D01_FINGERPRINT:
        raise ValueError("D01_FINGERPRINT_MISMATCH")
    _require_i64(space["dimension"], "VECTOR_DIMENSION", minimum=1)
    if not _is_valid_float32_vector_contract(space):
        raise ValueError("VIDEO_VECTOR_CONTRACT_INVALID")


def _check_video_policy(policy: Mapping[str, object]) -> None:
    for key, value in policy.items():
        if key == "sampling_policy_version":
            _require_i64(value, "POLICY_SAMPLING_VERSION", minimum=1)
        elif not _is_nonempty_str(value):
            raise ValueError(f"VIDEO_POLICY_{key.upper()}_INVALID")


def _binding_matches_inventory_source(
    binding: Mapping[str, object],
    inventory_entry: Mapping[str, object],
    window_source_sha256: object,
) -> bool:
    if binding["source_revision_id"] != inventory_entry["source_revision_id"]:
        return False
    if binding["authorization_ref"] != inventory_entry["authorization_ref"]:
        return False
    return inventory_entry["source_sha256"] == window_source_sha256


def _validated_occurrence(
    raw_binding: Mapping[str, object],
    by_occurrence: Mapping[str, dict[str, object]],
    window: Mapping[str, object],
    seen_in_window: set[str],
) -> str:
    binding = _exact_object(raw_binding, _BINDING_FIELDS, "EXPECTED_BINDING")
    occurrence_id = binding["occurrence_id"]
    inventory_entry = by_occurrence.get(occurrence_id) if type(occurrence_id) is str else None
    if inventory_entry is None or occurrence_id in seen_in_window:
        raise ValueError("EXPECTED_OCCURRENCE_UNKNOWN_OR_DUPLICATE")
    assert isinstance(occurrence_id, str)
    if not _binding_matches_inventory_source(binding, inventory_entry, window["source_sha256"]):
        raise ValueError("EXPECTED_OCCURRENCE_AUTHORIZATION_MISMATCH")
    expected_temporal = temporal_binding_sha256(
        window_fingerprint=window["window_fingerprint"],
        occurrence_id=occurrence_id,
        source_revision_id=binding["source_revision_id"],
        source_sha256=window["source_sha256"],
        authorization_ref=binding["authorization_ref"],
        stream_index=window["stream_index"],
        start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"],
        timebase_den=window["timebase_den"],
    )
    if binding["temporal_binding_sha256"] != expected_temporal:
        raise ValueError("TEMPORAL_BINDING_MISMATCH")
    return occurrence_id


def _bind_expected_occurrences(
    window: dict[str, object],
    by_occurrence: Mapping[str, dict[str, object]],
    seen_occurrences: set[str],
) -> None:
    bindings = window["occurrence_bindings"]
    if not isinstance(bindings, (list, tuple)) or not bindings:
        raise ValueError("EXPECTED_WINDOW_REQUIRES_OCCURRENCE")
    seen_in_window: set[str] = set()
    for raw_binding in bindings:
        occurrence_id = _validated_occurrence(raw_binding, by_occurrence, window, seen_in_window)
        seen_in_window.add(occurrence_id)
        seen_occurrences.add(occurrence_id)
    window["occurrence_bindings"] = tuple(
        sorted((dict(b) for b in bindings), key=lambda b: str(b["occurrence_id"]))
    )


def _validate_window_coordinates(window: Mapping[str, object]) -> None:
    for key in ("window_fingerprint", "source_sha256"):
        _require_digest(window[key], f"EXPECTED_{key.upper()}")
    int_keys = (
        "stream_index", "start_pts", "end_pts_exclusive",
        "timebase_num", "timebase_den", "sampling_policy_version",
    )
    for key in int_keys:
        _require_i64(window[key], f"EXPECTED_{key.upper()}", minimum=_minimum_for_coordinate_field(key))
    if int(window["end_pts_exclusive"]) <= int(window["start_pts"]):  # type: ignore[arg-type]
        raise ValueError("EXPECTED_WINDOW_INTERVAL_INVALID")
    for key in ("construction_id", "sampling_policy_id"):
        if not _is_nonempty_str(window[key]):
            raise ValueError(f"EXPECTED_{key.upper()}_INVALID")


def _validate_receipt_schemas(spec: VideoBuildSpec) -> None:
    supported_receipts = (
        spec.processor_receipt_schema_id == "vip07.video-processor-receipt.v1"
        and spec.seal_receipt_schema_id == "vip07.video-seal-receipt.v1"
    )
    if not supported_receipts or spec.admission_receipt_schema_id not in _VALID_ADMISSION_SCHEMA_IDS:
        raise ValueError("VIDEO_RECEIPT_SCHEMA_UNSUPPORTED")


def _validate_spec_header(spec: VideoBuildSpec) -> int:
    if type(spec.qualification_mode) is not str or spec.qualification_mode not in _VALID_QUALIFICATION_MODES:
        raise ValueError("QUALIFICATION_MODE_INVALID")
    requested_version = _require_i64(spec.video_storage_schema_version, "SCHEMA_VERSION", minimum=1)
    if requested_version not in (1, 2):
        raise ValueError("VIDEO_SCHEMA_VERSION_UNSUPPORTED")
    _validate_receipt_schemas(spec)
    if not _is_nonempty_str(spec.runtime_identity):
        raise ValueError("RUNTIME_IDENTITY_REQUIRED")
    return requested_version


def _validate_spec_space_and_policy(
    spec: VideoBuildSpec,
) -> tuple[dict[str, object], dict[str, object]]:
    space = _exact_object(spec.space, _SPACE_FIELDS, "VIDEO_SPACE")
    policy = _exact_object(spec.policy, _POLICY_FIELDS, "VIDEO_POLICY")
    if space["schema_id"] != "vip07.video-space.v1" or space["representation_kind"] != "VIDEO_WINDOW":
        raise ValueError("VIDEO_SPACE_SCHEMA_INVALID")
    if policy["schema_id"] != "vip07.video-policy.v1":
        raise ValueError("VIDEO_POLICY_SCHEMA_INVALID")
    _check_video_policy(policy)
    _check_video_space(space)
    return space, policy


def _has_negative_pts_window(expected: Sequence[Mapping[str, object]]) -> bool:
    return any(
        int(entry["start_pts"]) < 0 or int(entry["end_pts_exclusive"]) < 0  # type: ignore[arg-type]
        for entry in expected
    )


def _validated_inputs(
    spec: VideoBuildSpec,
) -> tuple[dict[str, object], dict[str, object], tuple[dict[str, object], ...], tuple[dict[str, object], ...], int]:
    requested_version = _validate_spec_header(spec)
    space, policy = _validate_spec_space_and_policy(spec)
    inventory = _canonical_array(spec.declared_inventory, _INVENTORY_FIELDS, "DECLARED_INVENTORY")
    expected = _canonical_array(
        _video_identity_expected_coverage(spec.expected_coverage),  # type: ignore[arg-type]
        _EXPECTED_FIELDS,
        "EXPECTED_COVERAGE",
    )
    by_occurrence = _index_inventory(inventory)
    seen_occurrences: set[str] = set()
    seen_fingerprints: set[str] = set()
    for window in expected:
        _validate_window_coordinates(window)
        _check_window_policy(window, policy, seen_fingerprints)
        _bind_expected_occurrences(window, by_occurrence, seen_occurrences)
    if seen_occurrences != set(by_occurrence):
        raise ValueError("DECLARED_OCCURRENCE_UNCOVERED")
    effective_version = 2 if (requested_version == 2 or _has_negative_pts_window(expected)) else 1
    return space, policy, inventory, expected, effective_version


def build_video_identity(spec: VideoBuildSpec) -> VideoIdentity:
    if not isinstance(spec, VideoBuildSpec):
        raise ValueError("VIDEO_BUILD_SPEC_REQUIRED")
    space, policy, inventory, expected, storage_schema_version = _validated_inputs(spec)
    space_id = _domain_sha(_VIDEO_SPACE_DOMAIN, canonical_json_bytes(space))
    policy_id = _domain_sha(_VIDEO_POLICY_DOMAIN, canonical_json_bytes(policy))
    inventory_id = _domain_sha(_VIDEO_INVENTORY_DOMAIN, canonical_json_bytes(list(inventory)))
    expected_id = _domain_sha(_VIDEO_EXPECTED_DOMAIN, canonical_json_bytes(list(expected)))
    generation = {
        "schema_id": "vip07.video-generation.v1",
        "video_space_id": space_id,
        "video_policy_id": policy_id,
        "runtime_identity": spec.runtime_identity,
        "qualification_mode": spec.qualification_mode,
        "video_storage_schema_version": storage_schema_version,
        "processor_receipt_schema_id": spec.processor_receipt_schema_id,
        "seal_receipt_schema_id": spec.seal_receipt_schema_id,
        "admission_receipt_schema_id": spec.admission_receipt_schema_id,
        "declared_inventory_sha256": inventory_id,
        "expected_coverage_sha256": expected_id,
    }
    generation_id = _domain_sha(_VIDEO_GENERATION_DOMAIN, canonical_json_bytes(generation))
    revision_id = _require_uuid4_string(
        spec.revision_id if spec.revision_id is not None else str(uuid.uuid4()),
        "VIDEO_REVISION_ID_INVALID",
    )
    manifest = {
        "schema_id": "vip07.video-manifest.v1",
        "video_generation_id": generation_id,
        "video_revision_id": revision_id,
        "video_space_id": space_id,
        "video_policy_id": policy_id,
        "space": space,
        "policy": policy,
        "generation": generation,
    }
    manifest_sha = _domain_sha(_VIDEO_MANIFEST_DOMAIN, canonical_json_bytes(manifest))
    return VideoIdentity(
        video_generation_id=generation_id,
        video_revision_id=revision_id,
        video_space_id=space_id,
        video_policy_id=policy_id,
        declared_inventory_sha256=inventory_id,
        expected_coverage_sha256=expected_id,
        immutable_manifest_sha256=manifest_sha,
        space=space,
        policy=policy,
        generation=generation,
        manifest=manifest,
        declared_inventory=inventory,
        expected_coverage=expected,
        runtime_identity=spec.runtime_identity,
    )


_SCHEMA_SQL = (
    "CREATE TABLE video_generation_state (singleton INTEGER PRIMARY KEY CHECK(singleton=1), video_generation_id TEXT NOT NULL UNIQUE, video_revision_id TEXT NOT NULL UNIQUE, video_space_id TEXT NOT NULL, video_policy_id TEXT NOT NULL, d01_fingerprint TEXT NOT NULL CHECK(length(d01_fingerprint)=64), declared_inventory_sha256 TEXT NOT NULL CHECK(length(declared_inventory_sha256)=64), expected_coverage_sha256 TEXT NOT NULL CHECK(length(expected_coverage_sha256)=64), immutable_manifest_sha256 TEXT NOT NULL CHECK(length(immutable_manifest_sha256)=64), vector_dimension INTEGER NOT NULL CHECK(vector_dimension BETWEEN 1 AND 9223372036854775807), vector_dtype TEXT NOT NULL CHECK(vector_dtype='<f4'), normalization_tolerance REAL NOT NULL CHECK(normalization_tolerance=0.000001), lifecycle_state TEXT NOT NULL CHECK(lifecycle_state='BUILDING'), committed_window_count INTEGER NOT NULL CHECK(committed_window_count BETWEEN 0 AND 9223372036854775807), committed_vector_bytes INTEGER NOT NULL CHECK(committed_vector_bytes BETWEEN 0 AND 9223372036854775807), qualification_mode TEXT NOT NULL CHECK(qualification_mode IN('SYNTHETIC','REAL_EG2','PERSONAL_LOCAL')))",
    "CREATE TABLE video_source_inventory (inventory_ordinal INTEGER PRIMARY KEY CHECK(inventory_ordinal BETWEEN 0 AND 9223372036854775807), occurrence_id TEXT NOT NULL UNIQUE, source_revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64), authorization_ref TEXT NOT NULL)",
    "CREATE TABLE video_expected_windows (expected_ordinal INTEGER PRIMARY KEY CHECK(expected_ordinal BETWEEN 0 AND 9223372036854775807), window_fingerprint TEXT NOT NULL UNIQUE CHECK(length(window_fingerprint)=64), source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64), stream_index INTEGER NOT NULL CHECK(stream_index BETWEEN 0 AND 9223372036854775807), start_pts INTEGER NOT NULL CHECK(start_pts BETWEEN 0 AND 9223372036854775807), end_pts_exclusive INTEGER NOT NULL CHECK(end_pts_exclusive BETWEEN 1 AND 9223372036854775807 AND end_pts_exclusive>start_pts), timebase_num INTEGER NOT NULL CHECK(timebase_num BETWEEN 1 AND 9223372036854775807), timebase_den INTEGER NOT NULL CHECK(timebase_den BETWEEN 1 AND 9223372036854775807), construction_id TEXT NOT NULL, sampling_policy_id TEXT NOT NULL, sampling_policy_version INTEGER NOT NULL CHECK(sampling_policy_version BETWEEN 1 AND 9223372036854775807))",
    "CREATE TABLE video_expected_occurrences (expected_ordinal INTEGER NOT NULL REFERENCES video_expected_windows(expected_ordinal), occurrence_id TEXT NOT NULL REFERENCES video_source_inventory(occurrence_id), source_revision_id TEXT NOT NULL, authorization_ref TEXT NOT NULL, temporal_binding_sha256 TEXT NOT NULL CHECK(length(temporal_binding_sha256)=64), PRIMARY KEY(expected_ordinal,occurrence_id))",
    "CREATE TABLE video_execution_outcomes (outcome_ordinal INTEGER PRIMARY KEY CHECK(outcome_ordinal BETWEEN 0 AND 9223372036854775807), subject_kind TEXT NOT NULL CHECK(subject_kind IN('OCCURRENCE','WINDOW')), subject_id TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN('PENDING','COMMITTED','UNAVAILABLE','NOT_OBSERVED','WITHHELD_BY_AUTHORIZATION','FAILED')), vector_row_id INTEGER, reason_code TEXT)",
    "CREATE TABLE video_windows (vector_row_id INTEGER PRIMARY KEY CHECK(vector_row_id BETWEEN 0 AND 9223372036854775807), window_fingerprint TEXT NOT NULL UNIQUE REFERENCES video_expected_windows(window_fingerprint), metadata_json BLOB NOT NULL, metadata_sha256 TEXT NOT NULL CHECK(length(metadata_sha256)=64), vector_sha256 TEXT NOT NULL CHECK(length(vector_sha256)=64), processor_receipt_sha256 TEXT NOT NULL CHECK(length(processor_receipt_sha256)=64))",
    "CREATE TABLE video_window_frames (vector_row_id INTEGER NOT NULL REFERENCES video_windows(vector_row_id), ordinal INTEGER NOT NULL CHECK(ordinal BETWEEN 0 AND 9223372036854775807), frame_id TEXT NOT NULL, pts INTEGER NOT NULL CHECK(pts BETWEEN 0 AND 9223372036854775807), decoded_input_sha256 TEXT NOT NULL CHECK(length(decoded_input_sha256)=64), PRIMARY KEY(vector_row_id,ordinal), UNIQUE(vector_row_id,frame_id))",
    "CREATE TABLE video_window_occurrences (vector_row_id INTEGER NOT NULL REFERENCES video_windows(vector_row_id), occurrence_id TEXT NOT NULL REFERENCES video_source_inventory(occurrence_id), source_revision_id TEXT NOT NULL, authorization_ref TEXT NOT NULL, temporal_binding_sha256 TEXT NOT NULL CHECK(length(temporal_binding_sha256)=64), PRIMARY KEY(vector_row_id,occurrence_id))",
    "CREATE TABLE video_processor_receipts (vector_row_id INTEGER PRIMARY KEY REFERENCES video_windows(vector_row_id), schema_id TEXT NOT NULL CHECK(schema_id='vip07.video-processor-receipt.v1'), receipt_sha256 TEXT NOT NULL UNIQUE CHECK(length(receipt_sha256)=64), canonical_json BLOB NOT NULL, evidence_scope TEXT NOT NULL CHECK(evidence_scope IN('preflight','forward_bound')), retained_frame_count INTEGER NOT NULL CHECK(retained_frame_count BETWEEN 1 AND 9223372036854775807))",
    "CREATE INDEX video_execution_subject_idx ON video_execution_outcomes(subject_kind,subject_id)",
    "CREATE INDEX video_occurrence_source_idx ON video_window_occurrences(occurrence_id,source_revision_id)",
)


def _schema_sql_for_version(version: int) -> tuple[str, ...]:
    if version == 1:
        return _SCHEMA_SQL
    if version != 2:
        raise ValueError("VIDEO_SCHEMA_VERSION_UNSUPPORTED")
    signed = []
    for statement in _SCHEMA_SQL:
        updated = (
            statement.replace(
                "start_pts BETWEEN 0 AND 9223372036854775807",
                "start_pts BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
            .replace(
                "end_pts_exclusive BETWEEN 1 AND 9223372036854775807",
                "end_pts_exclusive BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
            .replace(
                "pts BETWEEN 0 AND 9223372036854775807",
                "pts BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
        )
        signed.append(updated)
    return tuple(signed)


@dataclass
class VideoStore:
    paths: VideoRevisionPaths
    identity: VideoIdentity
    connection: sqlite3.Connection
    writer_lock: object
    active: bool = True

    def __enter__(self) -> "VideoStore":
        if not self.active:
            raise ValueError("VIDEO_STORE_CLOSED")
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        if self.active:
            self.active = False
            self.connection.close()

    def require_writer(self) -> sqlite3.Connection:
        if not self.active:
            raise ValueError("VIDEO_STORE_CLOSED")
        if getattr(self.writer_lock, "_fd", None) is None:
            raise ValueError("VIDEO_WRITER_OWNERSHIP_REQUIRED")
        return self.connection


def _sync_parent(path: Path) -> None:
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_new_file(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        os.close(fd)
    _sync_parent(path)


def _verify_sqlite_connection_pragmas(
    conn: sqlite3.Connection,
    journal_mode: object,
    sealed: bool,
) -> None:
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise ValueError("VIDEO_SQLITE_FOREIGN_KEYS_NOT_ENABLED")
    current_journal = str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
    if str(journal_mode).lower() != "wal" or current_journal != "wal":
        raise ValueError("VIDEO_SQLITE_WAL_NOT_ENABLED")
    if not sealed and conn.execute("PRAGMA synchronous").fetchone()[0] != 2:
        raise ValueError("VIDEO_SQLITE_SYNCHRONOUS_NOT_FULL")


def _connect_video_db(paths: VideoRevisionPaths) -> sqlite3.Connection:
    sealed = paths.seal_receipt.exists()
    target = f"file:{paths.database}?mode=ro&immutable=1" if sealed else str(paths.database)
    conn = sqlite3.connect(target, uri=sealed, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        if sealed:
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        else:
            journal_mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            conn.execute("PRAGMA synchronous=FULL")
        _verify_sqlite_connection_pragmas(conn, journal_mode, sealed)
        return conn
    except BaseException:
        conn.close()
        raise


def _seed_expected_windows_and_outcomes(
    conn: sqlite3.Connection,
    spec: VideoBuildSpec,
    start_ordinal: int,
) -> None:
    outcome_ordinal = start_ordinal
    window_cols = _EXPECTED_FIELDS[:-1]
    for window in spec.expected_coverage:
        conn.execute(
            "INSERT INTO video_expected_windows VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            tuple(window[key] for key in window_cols),
        )
        for binding in window["occurrence_bindings"]:  # type: ignore[attr-defined]
            conn.execute(
                "INSERT INTO video_expected_occurrences VALUES (?,?,?,?,?)",
                (window["expected_ordinal"],) + tuple(binding[key] for key in _BINDING_FIELDS),
            )
        conn.execute(
            "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
            (outcome_ordinal, "WINDOW", window["window_fingerprint"]),
        )
        outcome_ordinal += 1


def _initialize_video_db(
    conn: sqlite3.Connection,
    identity: VideoIdentity,
    spec: VideoBuildSpec,
) -> None:
    with conn:
        schema_version = int(identity.generation["video_storage_schema_version"])  # type: ignore[arg-type]
        for statement in _schema_sql_for_version(schema_version):
            conn.execute(statement)
        conn.execute(
            "INSERT INTO video_generation_state VALUES (1,?,?,?,?,?,?,?,?,?,?,?,'BUILDING',0,0,?)",
            (
                identity.video_generation_id,
                identity.video_revision_id,
                identity.video_space_id,
                identity.video_policy_id,
                identity.space["d01_fingerprint"],
                identity.declared_inventory_sha256,
                identity.expected_coverage_sha256,
                identity.immutable_manifest_sha256,
                identity.space["dimension"],
                identity.space["dtype"],
                identity.space["normalization_tolerance"],
                spec.qualification_mode,
            ),
        )
        for ordinal, entry in enumerate(spec.declared_inventory):
            conn.execute(
                "INSERT INTO video_source_inventory VALUES (?,?,?,?,?)",
                tuple(entry[key] for key in _INVENTORY_FIELDS),
            )
            conn.execute(
                "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
                (ordinal, "OCCURRENCE", entry["occurrence_id"]),
            )
        _seed_expected_windows_and_outcomes(conn, spec, len(spec.declared_inventory))


def _spec_from_identity(identity: VideoIdentity) -> VideoBuildSpec:
    return VideoBuildSpec(
        space=identity.space,
        policy=identity.policy,
        runtime_identity=identity.runtime_identity,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        revision_id=identity.video_revision_id,
        qualification_mode=str(identity.generation["qualification_mode"]),
        video_storage_schema_version=int(identity.generation["video_storage_schema_version"]),  # type: ignore[arg-type]
    )


def _validate_existing_schema(
    tables: set[str],
    conn: sqlite3.Connection,
    identity: VideoIdentity,
) -> None:
    if tables != _EXPECTED_REVISION_TABLES:
        raise ValueError("VIDEO_SCHEMA_MISMATCH")
    row = conn.execute(
        "SELECT video_generation_id, video_revision_id, immutable_manifest_sha256 "
        "FROM video_generation_state WHERE singleton=1"
    ).fetchone()
    expected = (
        identity.video_generation_id,
        identity.video_revision_id,
        identity.immutable_manifest_sha256,
    )
    if row is None or tuple(row) != expected:
        raise ValueError("VIDEO_DATABASE_IDENTITY_MISMATCH")


def _ensure_revision_tables(
    conn: sqlite3.Connection,
    create: bool,
    identity: VideoIdentity,
) -> None:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )
    tables = {row[0] for row in rows}
    if not tables:
        if not create:
            raise ValueError("VIDEO_SCHEMA_MISSING")
        _initialize_video_db(conn, identity, _spec_from_identity(identity))
    else:
        _validate_existing_schema(tables, conn, identity)


def _check_existing_revision(paths: VideoRevisionPaths, identity: VideoIdentity) -> None:
    required_files = (paths.manifest, paths.database, paths.vectors)
    if not all(file_path.is_file() for file_path in required_files):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if paths.manifest.read_bytes() != canonical_json_bytes(identity.manifest):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")


def _prepare_revision_files(paths: VideoRevisionPaths, identity: VideoIdentity) -> None:
    if not paths.root.exists():
        paths.root.mkdir(parents=True)
        paths.staging.mkdir()
        _write_new_file(paths.vectors, b"")
        _write_new_file(paths.manifest, canonical_json_bytes(identity.manifest))
    else:
        _check_existing_revision(paths, identity)


def _validate_open_revision_preconditions(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    create: bool,
    allow_finalization: bool,
) -> None:
    expected_root = video_revision_paths(
        paths.root.parents[2], identity.video_generation_id, identity.video_revision_id,
    ).root
    if paths.root != expected_root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    if paths.finalization_intent.exists() and not allow_finalization:
        raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
    if not paths.root.exists() and not create:
        raise ValueError("VIDEO_REVISION_MISSING")


@contextmanager
def open_video_revision(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    *,
    create: bool,
    _allow_finalization: bool = False,
) -> Iterator[VideoStore]:
    from persistent_local_index.storage import WriterLock

    _validate_open_revision_preconditions(paths, identity, create, _allow_finalization)
    paths.root.parent.mkdir(parents=True, exist_ok=True)
    with WriterLock(paths.lock) as lock:
        if paths.finalization_intent.exists() and not _allow_finalization:
            raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
        _prepare_revision_files(paths, identity)
        conn = _connect_video_db(paths)
        try:
            _ensure_revision_tables(conn, create, identity)
            store = VideoStore(paths, identity, conn, lock)
            try:
                yield store
            finally:
                store.close()
        except BaseException:
            conn.close()
            raise


def _write_committed_mirror(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    rows: int,
    committed_bytes: int,
) -> None:
    payload = canonical_json_bytes({
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": rows,
        "committed_vector_bytes": committed_bytes,
    })
    fd, temporary = tempfile.mkstemp(prefix=".committed-mirror.", dir=paths.root)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, paths.committed_mirror)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    _sync_parent(paths.committed_mirror)


def _video_committed_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    row = conn.execute(
        "SELECT committed_window_count, committed_vector_bytes "
        "FROM video_generation_state WHERE singleton=1"
    ).fetchone()
    if row is None:
        raise ValueError("VIDEO_GENERATION_STATE_MISSING")
    return (
        _require_i64(row[0], "COMMITTED_WINDOW_COUNT", minimum=0),
        _require_i64(row[1], "COMMITTED_VECTOR_BYTES", minimum=0),
    )


def _require_video_geometry(rows: int, size: int, width: int) -> None:
    from persistent_local_index.storage import require_committed_geometry

    require_committed_geometry(rows, size, width)


def _receipt_tensor_digests(receipt: Any) -> tuple[str | None, str | None]:
    processor_digest = receipt.processor_tensor_sha256
    model_digest = receipt.model_consumed_tensor_sha256
    if receipt.evidence_scope == "preflight":
        if processor_digest is not None or model_digest is not None:
            raise ValueError("PREFLIGHT_RECEIPT_DIGESTS_MUST_BE_NULL")
        return None, None
    return (
        _require_digest(processor_digest, "PROCESSOR_TENSOR_SHA256"),
        _require_digest(model_digest, "MODEL_CONSUMED_TENSOR_SHA256"),
    )


def _snapshot_frames(window: Any) -> tuple[list[str], list[str], list[dict[str, object]]]:
    frame_ids: list[str] = []
    frame_digests: list[str] = []
    frames: list[dict[str, object]] = []
    previous_pts: int | None = None
    for ordinal, frame in enumerate(window.frames):
        if not _is_nonempty_str(frame.frame_id):
            raise ValueError("VIDEO_FRAME_ID_INVALID")
        pts = _require_i64(frame.pts, "FRAME_PTS")
        if previous_pts is not None and pts <= previous_pts:
            raise ValueError("VIDEO_FRAME_PTS_NOT_STRICTLY_INCREASING")
        if not (window.start_pts <= pts < window.end_pts_exclusive):
            raise ValueError("VIDEO_FRAME_PTS_OUTSIDE_WINDOW")
        digest = _require_digest(frame.decoded_input_sha256, "FRAME_DECODED_INPUT_SHA256")
        frame_ids.append(frame.frame_id)
        frame_digests.append(digest)
        frames.append({
            "ordinal": ordinal,
            "frame_id": frame.frame_id,
            "pts": pts,
            "decoded_input_sha256": digest,
        })
        previous_pts = pts
    return frame_ids, frame_digests, frames


def _is_exact_string_tuple(candidate: object, expected: tuple[str, ...]) -> bool:
    if type(candidate) is not tuple or any(type(v) is not str for v in candidate):
        return False
    return candidate == expected


def _is_exact_digest_tuple(candidate: object, expected: tuple[str, ...]) -> bool:
    if type(candidate) is not tuple or any(not _is_sha256_str(v) for v in candidate):
        return False
    return candidate == expected


def _validate_receipt_frame_alignment(
    receipt: Any,
    frame_ids: list[str],
    frame_digests: list[str],
) -> None:
    expected_ids = tuple(frame_ids)
    if not _is_exact_string_tuple(receipt.frame_ids, expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_IDS_MISMATCH")
    if not _is_exact_digest_tuple(receipt.decoded_input_sha256s, tuple(frame_digests)):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_DIGESTS_MISMATCH")
    _validate_receipt_count_and_scope(receipt, expected_ids)


def _validate_receipt_count_and_scope(receipt: Any, expected_ids: tuple[str, ...]) -> None:
    if type(receipt.retained_frame_count) is not int or receipt.retained_frame_count != len(expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_COUNT_MISMATCH")
    if receipt.output_frame_ids is not None and not _is_exact_string_tuple(receipt.output_frame_ids, expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_OUTPUT_IDS_INVALID")
    if type(receipt.evidence_scope) is not str or receipt.evidence_scope not in ("preflight", "forward_bound"):
        raise ValueError("PROCESSOR_RECEIPT_SCOPE_INVALID")


def _snapshot_receipt(window: object, receipt: object) -> tuple[dict[str, object], bytes, str]:
    from vip_fvs.eg2_runtime import OrderedVideoWindow, ProcessorReceipt, _validate_window

    if type(window) is not OrderedVideoWindow or type(receipt) is not ProcessorReceipt:
        raise ValueError("VIDEO_WINDOW_AND_TYPED_RECEIPT_REQUIRED")
    fingerprint = _validate_window(window)
    if type(receipt.window_fingerprint) is not str or receipt.window_fingerprint != fingerprint:
        raise ValueError("PROCESSOR_RECEIPT_WINDOW_MISMATCH")
    if type(window.frames) is not tuple or not window.frames:
        raise ValueError("VIDEO_WINDOW_FRAMES_INVALID")
    frame_ids, frame_digests, frames = _snapshot_frames(window)
    _validate_receipt_frame_alignment(receipt, frame_ids, frame_digests)
    processor_digest, model_digest = _receipt_tensor_digests(receipt)
    obj = {
        "schema_id": "vip07.video-processor-receipt.v1",
        "window_fingerprint": fingerprint,
        "frame_ids": frame_ids,
        "decoded_input_sha256s": frame_digests,
        "retained_frame_count": len(frames),
        "output_frame_ids": list(receipt.output_frame_ids) if receipt.output_frame_ids is not None else None,
        "evidence_scope": receipt.evidence_scope,
        "processor_tensor_sha256": processor_digest,
        "model_consumed_tensor_sha256": model_digest,
    }
    raw = canonical_json_bytes(obj)
    return (
        {"frames": frames, "fingerprint": fingerprint},
        raw,
        _domain_sha(_VIDEO_PROCESSOR_RECEIPT_DOMAIN, raw),
    )


@dataclass(frozen=True)
class _PreparedWindowAppend:
    row_id: int
    outcome_ordinal: int
    fingerprint: str
    frames: list[dict[str, object]]
    actual_bindings: tuple[dict[str, object], ...]
    metadata_bytes: bytes
    metadata_sha: str
    vector_bytes: bytes
    vector_sha: str
    receipt_bytes: bytes
    receipt_sha: str
    evidence_scope: str
    retained_frame_count: int
    new_committed_bytes: int


def _serialize_and_validate_window_vector(
    vector: np.ndarray,
    space: Mapping[str, object],
) -> tuple[bytes, str]:
    arr = np.asarray(vector)
    if arr.dtype.kind != "f" or arr.dtype.itemsize != 4:
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    private = np.array(arr, dtype="<f4", order="C", copy=True)
    if private.shape != (space["dimension"],) or not np.isfinite(private).all():
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")
    norm = float(np.linalg.norm(private.astype(np.float64)))
    if norm == 0 or abs(norm - 1.0) > float(space["normalization_tolerance"]):  # type: ignore[arg-type]
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")
    vector_bytes = private.tobytes(order="C")
    return vector_bytes, _domain_sha(_VIDEO_WINDOW_VECTOR_DOMAIN, vector_bytes)


def _validate_window_metadata_and_bindings(
    window: Any,
    window_record: Mapping[str, Any],
    expected: Mapping[str, Any],
    occurrences: Sequence[Mapping[str, object]],
) -> tuple[bytes, str, tuple[dict[str, object], ...]]:
    fingerprint = str(window_record["fingerprint"])
    metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        "window_fingerprint": fingerprint,
        "frames": window_record["frames"],
        **{key: getattr(window, key) for key in _WINDOW_METADATA_COORD_FIELDS},
    }
    if any(metadata[key] != expected[key] for key in _WINDOW_METADATA_COORD_FIELDS):
        raise ValueError("VIDEO_WINDOW_METADATA_MISMATCH")
    actual_bindings = tuple(
        _exact_object(value, _BINDING_FIELDS, "VIDEO_OCCURRENCE_BINDING") for value in occurrences
    )
    wanted_bindings = tuple(dict(binding) for binding in expected["occurrence_bindings"])
    if sorted(actual_bindings, key=lambda item: str(item["occurrence_id"])) != sorted(
        wanted_bindings, key=lambda item: str(item["occurrence_id"])
    ):
        raise ValueError("VIDEO_WINDOW_OCCURRENCE_BINDINGS_MISMATCH")
    metadata_bytes = canonical_json_bytes(metadata)
    return metadata_bytes, _domain_sha(_VIDEO_WINDOW_METADATA_DOMAIN, metadata_bytes), actual_bindings


def _verify_pending_window_append_slot(
    store: VideoStore,
    conn: sqlite3.Connection,
    expected: Mapping[str, Any],
    vector_len: int,
) -> tuple[int, int, int]:
    committed_rows, committed_bytes = _video_committed_counts(conn)
    _require_video_geometry(committed_rows, committed_bytes, vector_len)
    if store.paths.vectors.stat().st_size != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
    new_committed_bytes = committed_bytes + vector_len
    _require_i64(committed_rows + 1, "COMMITTED_WINDOW_COUNT", minimum=0)
    _require_i64(new_committed_bytes, "COMMITTED_VECTOR_BYTES", minimum=0)
    outcome = conn.execute(
        "SELECT outcome_ordinal FROM video_execution_outcomes "
        "WHERE subject_kind='WINDOW' AND subject_id=? AND status='PENDING'",
        (expected["window_fingerprint"],),
    ).fetchone()
    if outcome is None:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    if expected["expected_ordinal"] != committed_rows:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    return committed_rows, int(outcome[0]), new_committed_bytes


def _prepare_window_append(
    store: VideoStore,
    conn: sqlite3.Connection,
    window_and_receipt: tuple[Any, Any],
    occurrences_and_vector: tuple[Sequence[Mapping[str, object]], np.ndarray],
) -> _PreparedWindowAppend:
    window, receipt = window_and_receipt
    occurrences, vector = occurrences_and_vector
    window_record, receipt_bytes, receipt_sha = _snapshot_receipt(window, receipt)
    fingerprint = str(window_record["fingerprint"])
    expected = next(
        (entry for entry in store.identity.expected_coverage if entry["window_fingerprint"] == fingerprint),
        None,
    )
    if expected is None:
        raise ValueError("VIDEO_WINDOW_NOT_EXPECTED")
    metadata_bytes, metadata_sha, actual_bindings = _validate_window_metadata_and_bindings(
        window, window_record, expected, occurrences,
    )
    vector_bytes, vector_sha = _serialize_and_validate_window_vector(vector, store.identity.space)
    row_id, outcome_ordinal, new_bytes = _verify_pending_window_append_slot(
        store, conn, expected, len(vector_bytes),
    )
    return _PreparedWindowAppend(
        row_id=row_id,
        outcome_ordinal=outcome_ordinal,
        fingerprint=fingerprint,
        frames=window_record["frames"],
        actual_bindings=actual_bindings,
        metadata_bytes=metadata_bytes,
        metadata_sha=metadata_sha,
        vector_bytes=vector_bytes,
        vector_sha=vector_sha,
        receipt_bytes=receipt_bytes,
        receipt_sha=receipt_sha,
        evidence_scope=receipt.evidence_scope,
        retained_frame_count=receipt.retained_frame_count,
        new_committed_bytes=new_bytes,
    )


def _mark_completed_window_occurrences(
    conn: sqlite3.Connection,
    actual_bindings: Sequence[Mapping[str, object]],
) -> None:
    for binding in actual_bindings:
        pending = conn.execute(
            "SELECT 1 FROM video_expected_windows ew "
            "JOIN video_expected_occurrences eo USING(expected_ordinal) "
            "LEFT JOIN video_windows vw USING(window_fingerprint) "
            "WHERE eo.occurrence_id=? AND vw.vector_row_id IS NULL LIMIT 1",
            (binding["occurrence_id"],),
        ).fetchone()
        if pending is None:
            conn.execute(
                "UPDATE video_execution_outcomes SET status='COMMITTED' "
                "WHERE subject_kind='OCCURRENCE' AND subject_id=?",
                (binding["occurrence_id"],),
            )


def _insert_window_rows_in_transaction(
    conn: sqlite3.Connection,
    prepared: _PreparedWindowAppend,
) -> None:
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        "INSERT INTO video_windows VALUES (?,?,?,?,?,?)",
        (
            prepared.row_id,
            prepared.fingerprint,
            prepared.metadata_bytes,
            prepared.metadata_sha,
            prepared.vector_sha,
            prepared.receipt_sha,
        ),
    )
    for frame in prepared.frames:
        conn.execute(
            "INSERT INTO video_window_frames VALUES (?,?,?,?,?)",
            (prepared.row_id, frame["ordinal"], frame["frame_id"], frame["pts"], frame["decoded_input_sha256"]),
        )
    for binding in prepared.actual_bindings:
        conn.execute(
            "INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)",
            (prepared.row_id,) + tuple(binding[key] for key in _BINDING_FIELDS),
        )
    conn.execute(
        "INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)",
        (
            prepared.row_id,
            "vip07.video-processor-receipt.v1",
            prepared.receipt_sha,
            prepared.receipt_bytes,
            prepared.evidence_scope,
            prepared.retained_frame_count,
        ),
    )
    conn.execute(
        "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? WHERE outcome_ordinal=?",
        (prepared.row_id, prepared.outcome_ordinal),
    )
    _mark_completed_window_occurrences(conn, prepared.actual_bindings)
    conn.execute(
        "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
        (prepared.row_id + 1, prepared.new_committed_bytes),
    )
    conn.execute("COMMIT")


def _reconcile_ambiguous_window_commit(
    store: VideoStore,
    conn: sqlite3.Connection,
    prepared: _PreparedWindowAppend,
) -> None:
    if conn.in_transaction:
        conn.execute("ROLLBACK")
    conn.close()
    check = sqlite3.connect(f"file:{store.paths.database}?mode=ro", uri=True)
    try:
        state = check.execute(
            "SELECT committed_window_count,committed_vector_bytes "
            "FROM video_generation_state WHERE singleton=1"
        ).fetchone()
        committed = check.execute(
            "SELECT vector_sha256 FROM video_windows WHERE vector_row_id=? AND window_fingerprint=?",
            (prepared.row_id, prepared.fingerprint),
        ).fetchone()
        if state != (prepared.row_id + 1, prepared.new_committed_bytes) or committed != (prepared.vector_sha,):
            raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")
    finally:
        check.close()
    store.connection = _connect_video_db(store.paths)


def append_video_window(
    store: VideoStore,
    window: object,
    receipt: object,
    occurrences: Sequence[Mapping[str, object]],
    vector: np.ndarray,
) -> int:
    conn = store.require_writer()
    _read_finalization_intent(store)
    prepared = _prepare_window_append(store, conn, (window, receipt), (occurrences, vector))
    with store.paths.vectors.open("ab") as handle:
        handle.write(prepared.vector_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    fault_hook = getattr(store, "fault_hook", None)
    if fault_hook is not None:
        fault_hook("vector_fsynced")
    try:
        _insert_window_rows_in_transaction(conn, prepared)
    except BaseException:
        _reconcile_ambiguous_window_commit(store, conn, prepared)
    if fault_hook is not None:
        fault_hook("sqlite_committed")
    _write_committed_mirror(
        store.paths, store.identity, prepared.row_id + 1, prepared.new_committed_bytes,
    )
    return prepared.row_id


def _truncate_vector_tail(
    store: VideoStore,
    physical: int,
    committed_bytes: int,
    row_width: int,
) -> None:
    tail = physical - committed_bytes
    if tail % row_width:
        raise ValueError("VIDEO_VECTOR_TAIL_NOT_ROW_ALIGNED")
    with store.paths.vectors.open("r+b") as handle:
        handle.truncate(committed_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    _sync_parent(store.paths.vectors)


def _is_clean_wal_checkpoint(checkpoint: Any) -> bool:
    if checkpoint is None or checkpoint[0] != 0:
        return False
    return checkpoint[1] == checkpoint[2]


def _checkpoint_recovery(conn: sqlite3.Connection, store: VideoStore) -> None:
    checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if not _is_clean_wal_checkpoint(checkpoint):
        raise ValueError("VIDEO_SQLITE_RECOVERY_CHECKPOINT_FAILED")
    for suffix in ("-wal", "-journal"):
        sidecar = Path(str(store.paths.database) + suffix)
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT")


def recover_video_revision(store: VideoStore) -> tuple[int, int]:
    conn = store.require_writer()
    _read_finalization_intent(store)
    _checkpoint_recovery(conn, store)
    rows, committed_bytes = _video_committed_counts(conn)
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    _require_video_geometry(rows, committed_bytes, row_width)
    physical = store.paths.vectors.stat().st_size
    if physical < committed_bytes:
        raise ValueError("VIDEO_VECTOR_SHORTER_THAN_COMMITTED")
    stale_mirror = _validate_committed_prefix(store, rows, committed_bytes, allow_stale_mirror=True)
    if physical > committed_bytes:
        _truncate_vector_tail(store, physical, committed_bytes, row_width)
    if stale_mirror:
        _write_committed_mirror(store.paths, store.identity, rows, committed_bytes)
    return rows, committed_bytes


_MIRROR_FIELDS = frozenset({
    "video_generation_id", "video_revision_id", "committed_window_count", "committed_vector_bytes",
})


def _is_valid_mirror_document(mirror: Mapping[str, object], identity: VideoIdentity) -> bool:
    if set(mirror) != _MIRROR_FIELDS:
        return False
    if (mirror.get("video_generation_id"), mirror.get("video_revision_id")) != (
        identity.video_generation_id, identity.video_revision_id,
    ):
        return False
    return (
        type(mirror.get("committed_window_count")) is int
        and type(mirror.get("committed_vector_bytes")) is int
    )


def _read_mirror_counts(store: VideoStore, identity: VideoIdentity) -> tuple[int, int]:
    mirror = parse_canonical_json(store.paths.committed_mirror.read_bytes())
    if not _is_valid_mirror_document(mirror, identity):
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    return int(mirror["committed_window_count"]), int(mirror["committed_vector_bytes"])  # type: ignore[arg-type]


def _check_orphan_evidence(conn: sqlite3.Connection) -> None:
    for table in ("video_window_frames", "video_window_occurrences", "video_processor_receipts"):
        orphan = conn.execute(
            f"SELECT 1 FROM {table} evidence LEFT JOIN video_windows w USING(vector_row_id) "
            "WHERE w.vector_row_id IS NULL LIMIT 1"
        ).fetchone()
        if orphan:
            raise ValueError("VIDEO_COMMITTED_ORPHAN_EVIDENCE")


def _load_committed_windows(conn: sqlite3.Connection, rows: int) -> list[sqlite3.Row]:
    dense_ids = tuple(range(rows))
    window_ids = tuple(row[0] for row in conn.execute("SELECT vector_row_id FROM video_windows ORDER BY vector_row_id"))
    if window_ids != dense_ids:
        raise ValueError("VIDEO_COMMITTED_ROW_IDS_INVALID")
    _check_orphan_evidence(conn)
    receipt_ids = tuple(
        row[0] for row in conn.execute("SELECT vector_row_id FROM video_processor_receipts ORDER BY vector_row_id")
    )
    if receipt_ids != dense_ids:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_ROW_SET_INVALID")
    windows = conn.execute("SELECT * FROM video_windows ORDER BY vector_row_id").fetchall()
    if len(windows) != rows:
        raise ValueError("VIDEO_COMMITTED_WINDOW_COUNT_MISMATCH")
    return windows


def _check_committed_bindings(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    actual_bindings = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT ew.expected_ordinal,eo.occurrence_id,eo.source_revision_id,"
            "eo.authorization_ref,eo.temporal_binding_sha256 "
            "FROM video_expected_occurrences eo JOIN video_expected_windows ew USING(expected_ordinal) "
            "ORDER BY ew.expected_ordinal,eo.occurrence_id"
        )
    )
    expected_bindings = tuple(
        (
            item["expected_ordinal"],
            binding["occurrence_id"],
            binding["source_revision_id"],
            binding["authorization_ref"],
            binding["temporal_binding_sha256"],
        )
        for item in identity.expected_coverage
        for binding in sorted(item["occurrence_bindings"], key=lambda value: value["occurrence_id"])  # type: ignore[attr-defined]
    )
    if actual_bindings != expected_bindings:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_BINDINGS_MISMATCH")


def _check_committed_expected_windows(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    coverage_fields = _EXPECTED_FIELDS[:-1]
    actual_expected = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT expected_ordinal,window_fingerprint,source_sha256,stream_index,"
            "start_pts,end_pts_exclusive,timebase_num,timebase_den,construction_id,"
            "sampling_policy_id,sampling_policy_version "
            "FROM video_expected_windows ORDER BY expected_ordinal"
        )
    )
    expected_windows = tuple(
        tuple(item[field_name] for field_name in coverage_fields)
        for item in identity.expected_coverage
    )
    if actual_expected != expected_windows:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_WINDOWS_MISMATCH")


def _check_committed_inventory(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    actual_inventory = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref "
            "FROM video_source_inventory ORDER BY inventory_ordinal"
        )
    )
    expected_inventory = tuple(
        tuple(item[field_name] for field_name in _INVENTORY_FIELDS)
        for item in identity.declared_inventory
    )
    if actual_inventory != expected_inventory:
        raise ValueError("VIDEO_COMMITTED_INVENTORY_MISMATCH")
    _check_committed_expected_windows(conn, identity)


_GENERATION_STATE_IDENTITY_COLS = (
    "video_generation_id", "video_revision_id", "video_space_id", "video_policy_id",
    "d01_fingerprint", "declared_inventory_sha256", "expected_coverage_sha256",
    "immutable_manifest_sha256", "vector_dimension", "vector_dtype",
    "normalization_tolerance", "qualification_mode",
)


def _check_committed_state(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    state = conn.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
    expected = (
        identity.video_generation_id,
        identity.video_revision_id,
        identity.video_space_id,
        identity.video_policy_id,
        identity.space["d01_fingerprint"],
        identity.declared_inventory_sha256,
        identity.expected_coverage_sha256,
        identity.immutable_manifest_sha256,
        identity.space["dimension"],
        identity.space["dtype"],
        identity.space["normalization_tolerance"],
        identity.generation["qualification_mode"],
    )
    if state is None or tuple(state[key] for key in _GENERATION_STATE_IDENTITY_COLS) != expected:
        raise ValueError("VIDEO_COMMITTED_STATE_IDENTITY_INVALID")


def _collect_occurrence_window_ordinals(
    identity: VideoIdentity,
) -> dict[object, list[int]]:
    required_by_occ: dict[object, list[int]] = {
        item["occurrence_id"]: [] for item in identity.declared_inventory
    }
    for index, coverage in enumerate(identity.expected_coverage):
        for binding in coverage["occurrence_bindings"]:  # type: ignore[attr-defined]
            required_by_occ[binding["occurrence_id"]].append(index)
    return required_by_occ


def _build_expected_execution_outcomes(
    identity: VideoIdentity,
    rows: int,
) -> dict[tuple[str, object], tuple[str, int | None]]:
    required_by_occ = _collect_occurrence_window_ordinals(identity)
    expected_outcomes: dict[tuple[str, object], tuple[str, int | None]] = {
        ("OCCURRENCE", item["occurrence_id"]): (
            "COMMITTED" if all(idx < rows for idx in required_by_occ[item["occurrence_id"]]) else "PENDING",
            None,
        )
        for item in identity.declared_inventory
    }
    for index, coverage in enumerate(identity.expected_coverage):
        committed = index < rows
        expected_outcomes[("WINDOW", coverage["window_fingerprint"])] = (
            "COMMITTED" if committed else "PENDING",
            index if committed else None,
        )
    return expected_outcomes


def _single_outcome_matches(
    outcome: sqlite3.Row,
    expected_outcomes: Mapping[tuple[str, object], tuple[str, int | None]],
) -> bool:
    if outcome["reason_code"] is not None:
        return False
    key = (outcome["subject_kind"], outcome["subject_id"])
    return (outcome["status"], outcome["vector_row_id"]) == expected_outcomes[key]


def _outcomes_match_expected(
    outcomes: tuple[sqlite3.Row, ...],
    expected_outcomes: Mapping[tuple[str, object], tuple[str, int | None]],
) -> bool:
    if tuple(outcome["outcome_ordinal"] for outcome in outcomes) != tuple(range(len(expected_outcomes))):
        return False
    outcome_keys = tuple((outcome["subject_kind"], outcome["subject_id"]) for outcome in outcomes)
    if len(outcome_keys) != len(set(outcome_keys)) or set(outcome_keys) != set(expected_outcomes):
        return False
    return all(_single_outcome_matches(outcome, expected_outcomes) for outcome in outcomes)


def _check_execution_outcomes(
    identity: VideoIdentity,
    rows: int,
    conn: sqlite3.Connection,
) -> None:
    expected_outcomes = _build_expected_execution_outcomes(identity, rows)
    outcomes = tuple(
        conn.execute(
            "SELECT outcome_ordinal,subject_kind,subject_id,status,vector_row_id,reason_code "
            "FROM video_execution_outcomes ORDER BY outcome_ordinal"
        )
    )
    if not _outcomes_match_expected(outcomes, expected_outcomes):
        raise ValueError("VIDEO_COMMITTED_OUTCOMES_INVALID")


def _validate_row_bindings(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    expected: Mapping[str, Any],
) -> None:
    expected_row_bindings = tuple(
        sorted(
            (
                binding["occurrence_id"],
                binding["source_revision_id"],
                binding["authorization_ref"],
                binding["temporal_binding_sha256"],
            )
            for binding in expected["occurrence_bindings"]
        )
    )
    actual_row_bindings = tuple(
        tuple(item)
        for item in conn.execute(
            "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
            "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id",
            (row["vector_row_id"],),
        )
    )
    if actual_row_bindings != expected_row_bindings:
        raise ValueError("VIDEO_COMMITTED_ROW_BINDINGS_INVALID")


def _is_valid_persisted_frame_row(frame: sqlite3.Row, start_pts: int, end_pts_exclusive: int) -> bool:
    pts = frame["pts"]
    if type(pts) is not int or not (start_pts <= pts < end_pts_exclusive):
        return False
    return _is_sha256_str(frame["decoded_input_sha256"])


def _validate_persisted_frames(
    frames: Sequence[sqlite3.Row],
    expected: Mapping[str, Any],
    parsed_metadata: Mapping[str, Any],
    row: sqlite3.Row,
) -> None:
    start_pts, end_pts = int(expected["start_pts"]), int(expected["end_pts_exclusive"])
    if not all(_is_valid_persisted_frame_row(frame, start_pts, end_pts) for frame in frames):
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ordered_video_window_fingerprint,
    )

    persisted_window = OrderedVideoWindow(
        source_sha256=parsed_metadata["source_sha256"],
        stream_index=parsed_metadata["stream_index"],
        start_pts=parsed_metadata["start_pts"],
        end_pts_exclusive=parsed_metadata["end_pts_exclusive"],
        timebase_num=parsed_metadata["timebase_num"],
        timebase_den=parsed_metadata["timebase_den"],
        construction_id=parsed_metadata["construction_id"],
        sampling_policy_id=parsed_metadata["sampling_policy_id"],
        sampling_policy_version=parsed_metadata["sampling_policy_version"],
        frames=tuple(
            OrderedVideoFrame(frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], None)
            for frame in frames
        ),
    )
    if ordered_video_window_fingerprint(persisted_window) != row["window_fingerprint"]:
        raise ValueError("VIDEO_COMMITTED_D01_FINGERPRINT_MISMATCH")


def _validate_committed_tensor_scope(receipt_json: Mapping[str, object]) -> None:
    scope = receipt_json.get("evidence_scope")
    if scope == "preflight":
        if (
            receipt_json.get("processor_tensor_sha256") is not None
            or receipt_json.get("model_consumed_tensor_sha256") is not None
        ):
            raise ValueError("VIDEO_COMMITTED_PREFLIGHT_DIGESTS_INVALID")
    elif scope == "forward_bound":
        _require_digest(receipt_json.get("processor_tensor_sha256"), "PROCESSOR_TENSOR_SHA256")
        _require_digest(receipt_json.get("model_consumed_tensor_sha256"), "MODEL_CONSUMED_TENSOR_SHA256")
    else:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_SCOPE_INVALID")


def _has_valid_receipt_scalar_types(
    receipt_json: Mapping[str, object],
    receipt: sqlite3.Row,
) -> bool:
    if set(receipt_json) != _PROCESSOR_RECEIPT_FIELDS:
        return False
    str_values = (
        receipt["schema_id"],
        receipt["evidence_scope"],
        receipt_json.get("schema_id"),
        receipt_json.get("window_fingerprint"),
        receipt_json.get("evidence_scope"),
    )
    if any(type(val) is not str for val in str_values):
        return False
    return (
        type(receipt["retained_frame_count"]) is int
        and type(receipt_json.get("retained_frame_count")) is int
    )


def _has_valid_receipt_list_types(receipt_json: Mapping[str, object]) -> bool:
    if not _is_string_list(receipt_json.get("frame_ids")):
        return False
    if not _is_string_list(receipt_json.get("decoded_input_sha256s")):
        return False
    output_ids = receipt_json.get("output_frame_ids")
    return output_ids is None or _is_string_list(output_ids)


def _validate_receipt_shape(receipt_json: Mapping[str, object], receipt: sqlite3.Row) -> None:
    if not _has_valid_receipt_scalar_types(receipt_json, receipt) or not _has_valid_receipt_list_types(receipt_json):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")


def _is_strictly_ordered_dense_frame_set(frames: Sequence[sqlite3.Row]) -> bool:
    if not frames or tuple(frame["ordinal"] for frame in frames) != tuple(range(len(frames))):
        return False
    return all(frames[i]["pts"] < frames[i + 1]["pts"] for i in range(len(frames) - 1))


def _receipt_matches_persisted_frames(
    receipt: sqlite3.Row,
    receipt_json: Mapping[str, object],
    row: sqlite3.Row,
    frames: Sequence[sqlite3.Row],
) -> bool:
    frame_ids = [frame["frame_id"] for frame in frames]
    frame_digests = [frame["decoded_input_sha256"] for frame in frames]
    expected_pairs = (
        (receipt["schema_id"], "vip07.video-processor-receipt.v1"),
        (receipt["retained_frame_count"], len(frames)),
        (receipt_json.get("window_fingerprint"), row["window_fingerprint"]),
        (receipt_json.get("frame_ids"), frame_ids),
        (receipt_json.get("decoded_input_sha256s"), frame_digests),
        (receipt_json.get("retained_frame_count"), len(frames)),
        (receipt["evidence_scope"], receipt_json.get("evidence_scope")),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _validate_window_receipt(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    expected: Mapping[str, Any],
    parsed_metadata: Mapping[str, Any],
) -> None:
    frames = conn.execute(
        "SELECT ordinal,frame_id,pts,decoded_input_sha256 "
        "FROM video_window_frames WHERE vector_row_id=? ORDER BY ordinal",
        (row["vector_row_id"],),
    ).fetchall()
    receipt = conn.execute(
        "SELECT * FROM video_processor_receipts WHERE vector_row_id=?",
        (row["vector_row_id"],),
    ).fetchone()
    if receipt is None:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_MISSING")
    raw_receipt = bytes(receipt["canonical_json"])
    receipt_json = parse_canonical_json(raw_receipt)
    if not _is_strictly_ordered_dense_frame_set(frames):
        raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")
    _validate_receipt_shape(receipt_json, receipt)
    if not _receipt_matches_persisted_frames(receipt, receipt_json, row, frames):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    frame_ids = [frame["frame_id"] for frame in frames]
    if receipt_json.get("output_frame_ids") not in (None, frame_ids):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_OUTPUT_IDS_INVALID")
    _validate_committed_tensor_scope(receipt_json)
    _validate_persisted_frames(frames, expected, parsed_metadata, row)
    _validate_row_bindings(conn, row, expected)
    computed_sha = _domain_sha(_VIDEO_PROCESSOR_RECEIPT_DOMAIN, raw_receipt)
    if computed_sha != receipt["receipt_sha256"] or receipt["receipt_sha256"] != row["processor_receipt_sha256"]:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_CORRUPT")


def _committed_metadata(
    row: sqlite3.Row,
    identity: VideoIdentity,
    conn: sqlite3.Connection,
) -> tuple[dict[str, object], Mapping[str, object]]:
    metadata = bytes(row["metadata_json"])
    if _domain_sha(_VIDEO_WINDOW_METADATA_DOMAIN, metadata) != row["metadata_sha256"]:
        raise ValueError("VIDEO_COMMITTED_METADATA_CORRUPT")
    parsed_metadata = parse_canonical_json(metadata)
    expected = identity.expected_coverage[row["vector_row_id"]]
    frames = [
        {
            "ordinal": frame["ordinal"],
            "frame_id": frame["frame_id"],
            "pts": frame["pts"],
            "decoded_input_sha256": frame["decoded_input_sha256"],
        }
        for frame in conn.execute(
            "SELECT ordinal,frame_id,pts,decoded_input_sha256 "
            "FROM video_window_frames WHERE vector_row_id=? ORDER BY ordinal",
            (row["vector_row_id"],),
        )
    ]
    expected_metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        **{key: expected[key] for key in expected if key not in ("expected_ordinal", "occurrence_bindings")},
        "window_fingerprint": expected["window_fingerprint"],
        "frames": frames,
    }
    if canonical_json_bytes(parsed_metadata) != canonical_json_bytes(expected_metadata):
        raise ValueError("VIDEO_COMMITTED_METADATA_FIELDS_INVALID")
    return parsed_metadata, expected


@dataclass(frozen=True)
class _VectorReadSource:
    payload: bytes | None
    handle: Any


def _read_row_vector_bytes(source: _VectorReadSource, offset: int, row_width: int) -> bytes:
    if source.payload is None:
        source.handle.seek(offset)
        return source.handle.read(row_width)
    return source.payload[offset:offset + row_width]


def _validate_committed_vector_from_source(
    row: sqlite3.Row,
    store: VideoStore,
    source: _VectorReadSource,
) -> None:
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    offset = int(row["vector_row_id"]) * row_width
    vector_bytes = _read_row_vector_bytes(source, offset, row_width)
    if len(vector_bytes) != row_width or _domain_sha(_VIDEO_WINDOW_VECTOR_DOMAIN, vector_bytes) != row["vector_sha256"]:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    vector = np.frombuffer(vector_bytes, dtype="<f4")
    tol = float(store.identity.space["normalization_tolerance"])  # type: ignore[arg-type]
    if not np.isfinite(vector).all() or abs(float(np.linalg.norm(vector.astype(np.float64))) - 1.0) > tol:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")


def _is_valid_stale_mirror_geometry(
    mirror_rows: int,
    mirror_bytes: int,
    rows: int,
    row_width: int,
) -> bool:
    if not (0 <= mirror_rows < rows) or mirror_bytes < 0:
        return False
    return mirror_bytes == mirror_rows * row_width


def _check_committed_mirror_state(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    allow_stale_mirror: bool,
) -> bool:
    if not store.paths.committed_mirror.exists():
        return bool(allow_stale_mirror and rows > 0)
    mirror_rows, mirror_bytes = _read_mirror_counts(store, store.identity)
    if (mirror_rows, mirror_bytes) == (rows, committed_bytes):
        return False
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    if not _is_valid_stale_mirror_geometry(mirror_rows, mirror_bytes, rows, row_width):
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    if not allow_stale_mirror:
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    return True


def _validate_committed_prefix(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    *,
    allow_stale_mirror: bool = False,
    vector_payload: bytes | None = None,
) -> bool:
    conn = store.connection
    identity = store.identity
    if type(rows) is not int or not (0 <= rows <= len(identity.expected_coverage)):
        raise ValueError("VIDEO_COMMITTED_ROW_COUNT_INVALID")
    _check_committed_state(conn, identity)
    _check_committed_inventory(conn, identity)
    _check_committed_bindings(conn, identity)
    windows = _load_committed_windows(conn, rows)
    vector_handle = store.paths.vectors.open("rb") if vector_payload is None else None
    source = _VectorReadSource(payload=vector_payload, handle=vector_handle)
    try:
        for row in windows:
            _validate_committed_vector_from_source(row, store, source)
            parsed_metadata, expected = _committed_metadata(row, identity, conn)
            _validate_window_receipt(conn, row, expected, parsed_metadata)
    finally:
        if vector_handle is not None:
            vector_handle.close()
    _check_execution_outcomes(identity, rows, conn)
    return _check_committed_mirror_state(store, rows, committed_bytes, allow_stale_mirror)


def _expected_finalization_intent_record(identity: VideoIdentity) -> dict[str, object]:
    return {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
    }


def _read_finalization_intent(store: VideoStore) -> dict[str, object] | None:
    if not store.paths.finalization_intent.exists():
        return None
    expected = _expected_finalization_intent_record(store.identity)
    try:
        actual = parse_canonical_json(store.paths.finalization_intent.read_bytes())
    except ValueError as exc:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID") from exc
    if actual != expected:
        raise ValueError("VIDEO_FINALIZATION_INTENT_MISMATCH")
    raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")


def _validate_complete_revision(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    *,
    vector_payload: bytes | None = None,
) -> None:
    if rows > len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_WINDOW_SET_MISMATCH")
    _validate_committed_prefix(store, rows, committed_bytes, vector_payload=vector_payload)
    if rows != len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_INCOMPLETE")


def begin_video_finalization(store: VideoStore) -> dict[str, object]:
    conn = store.require_writer()
    record = _expected_finalization_intent_record(store.identity)
    try:
        _read_finalization_intent(store)
    except ValueError as exc:
        if str(exc) == "VIDEO_FINALIZATION_ALREADY_STARTED":
            rows, committed_bytes = _video_committed_counts(conn)
            _validate_complete_revision(store, rows, committed_bytes)
            return record
        raise
    rows, committed_bytes = _video_committed_counts(conn)
    _validate_complete_revision(store, rows, committed_bytes)
    _write_new_file(store.paths.finalization_intent, canonical_json_bytes(record))
    _sync_parent(store.paths.finalization_intent)
    return record


def _logical_record(row: sqlite3.Row) -> dict[str, object]:
    item = dict(row)
    for key, value in tuple(item.items()):
        if isinstance(value, bytes) and key in ("metadata_json", "canonical_json"):
            item[key] = parse_canonical_json(value)
    return item


_LOGICAL_PROJECTION_QUERIES: tuple[tuple[str, str], ...] = (
    ("declared_inventory", "SELECT * FROM video_source_inventory ORDER BY inventory_ordinal"),
    ("expected_coverage", "SELECT * FROM video_expected_windows ORDER BY expected_ordinal"),
    ("execution_outcomes", "SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal"),
    ("windows", "SELECT * FROM video_windows ORDER BY vector_row_id"),
    ("window_frames", "SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal"),
    ("occurrence_bindings", "SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"),
    ("processor_receipts", "SELECT * FROM video_processor_receipts ORDER BY vector_row_id"),
)


def _logical_records_sha256(conn: sqlite3.Connection) -> str:
    records: dict[str, list[dict[str, object]]] = {
        name: [_logical_record(row) for row in conn.execute(query)]
        for name, query in _LOGICAL_PROJECTION_QUERIES
    }
    expected_coverage = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = [
            dict(binding)
            for binding in conn.execute(
                "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                "FROM video_expected_occurrences WHERE expected_ordinal=? ORDER BY occurrence_id",
                (row["expected_ordinal"],),
            )
        ]
        expected_coverage.append(item)
    records["expected_coverage"] = expected_coverage
    return _domain_sha(_VIDEO_LOGICAL_RECORDS_DOMAIN, canonical_json_bytes(records))


@dataclass(frozen=True)
class _SealValidationContext:
    paths: VideoRevisionPaths
    identity: VideoIdentity
    seal: Mapping[str, object]
    require_receipt_file: bool
    manifest_payload: bytes | None
    seal_payload: bytes | None
    database_payload: bytes | None
    vector_payload: bytes | None
    database_fd: int | None


def _is_valid_seal_header(seal: Mapping[str, object], expected_mode: object) -> bool:
    if seal.get("schema_id") != "vip07.video-seal-receipt.v1":
        return False
    if seal.get("qualification_mode") != expected_mode:
        return False
    return seal.get("coverage_state") == "COMPLETE"


def _validate_seal_header_and_identity(
    identity: VideoIdentity,
    seal: Mapping[str, object],
) -> None:
    if set(seal) != _SEAL_RECEIPT_FIELDS:
        raise ValueError("VIDEO_SEAL_RECEIPT_FIELDS_INVALID")
    if not _is_valid_seal_header(seal, identity.generation["qualification_mode"]):
        raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")
    fixed = {
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "vector_dimension": identity.space["dimension"],
        "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
    }
    if any(type(seal.get(k)) is not type(v) or seal[k] != v for k, v in fixed.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    for key in ("logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256"):
        _require_digest(seal.get(key), f"SEAL_{key.upper()}")


def _manifest_bytes_match_identity(
    manifest_file: Path,
    persisted_manifest: bytes,
    identity: VideoIdentity,
) -> bool:
    if not manifest_file.is_file() or persisted_manifest != canonical_json_bytes(identity.manifest):
        return False
    return _domain_sha(_VIDEO_MANIFEST_DOMAIN, persisted_manifest) == identity.immutable_manifest_sha256


def _verify_seal_manifest_intent_and_receipt(ctx: _SealValidationContext) -> None:
    paths, identity = ctx.paths, ctx.identity
    persisted_manifest = paths.manifest.read_bytes() if ctx.manifest_payload is None else ctx.manifest_payload
    if not _manifest_bytes_match_identity(paths.manifest, persisted_manifest, identity):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    intent = _expected_finalization_intent_record(identity)
    if not paths.finalization_intent.is_file() or parse_canonical_json(paths.finalization_intent.read_bytes()) != intent:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID")
    if ctx.require_receipt_file:
        _verify_persisted_seal_receipt(ctx)


def _verify_persisted_seal_receipt(ctx: _SealValidationContext) -> None:
    target = ctx.paths.seal_receipt
    if not target.is_file():
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
    persisted = target.read_bytes() if ctx.seal_payload is None else ctx.seal_payload
    if persisted != canonical_json_bytes(dict(ctx.seal)):
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")


def _require_no_sqlite_sidecars(database_path: Path, error_code: str) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(database_path) + suffix).exists():
            raise ValueError(error_code)


def _validate_seal_files_and_digests(ctx: _SealValidationContext) -> bytes:
    _verify_seal_manifest_intent_and_receipt(ctx)
    paths, seal = ctx.paths, ctx.seal
    persisted_database = paths.database.read_bytes() if ctx.database_payload is None else ctx.database_payload
    persisted_vectors = paths.vectors.read_bytes() if ctx.vector_payload is None else ctx.vector_payload
    db_match = hashlib.sha256(persisted_database).hexdigest() == seal["sqlite_file_sha256"]
    vec_match = hashlib.sha256(persisted_vectors).hexdigest() == seal["vector_file_sha256"]
    if not db_match or not vec_match:
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")
    _require_no_sqlite_sidecars(paths.database, "VIDEO_SQLITE_SIDECAR_REMAINS")
    if ctx.database_payload is not None and ctx.database_fd is None:
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    return persisted_vectors


def _sealed_counts_match_state(
    ctx: _SealValidationContext,
    persisted_vectors: bytes,
    rows: int,
    committed_bytes: int,
) -> bool:
    seal = ctx.seal
    if type(seal.get("committed_window_count")) is not int or type(seal.get("committed_vector_bytes")) is not int:
        return False
    if (seal["committed_window_count"], seal["committed_vector_bytes"]) != (rows, committed_bytes):
        return False
    observed_vec_len = len(persisted_vectors) if ctx.vector_payload is not None else ctx.paths.vectors.stat().st_size
    if observed_vec_len != committed_bytes:
        return False
    return committed_bytes == rows * int(ctx.identity.space["dimension"]) * 4  # type: ignore[arg-type]


def _validate_sealed_db_and_logical_records(
    ctx: _SealValidationContext,
    persisted_vectors: bytes,
) -> None:
    db = (
        _open_video_database_snapshot(ctx.database_fd)
        if ctx.database_fd is not None
        else sqlite3.connect(f"file:{ctx.paths.database}?mode=ro&immutable=1", uri=True)
    )
    db.row_factory = sqlite3.Row
    try:
        rows, committed_bytes = _video_committed_counts(db)
        row_width = int(ctx.identity.space["dimension"]) * 4  # type: ignore[arg-type]
        _require_video_geometry(rows, committed_bytes, row_width)
        store = VideoStore(ctx.paths, ctx.identity, db, object())
        _validate_complete_revision(store, rows, committed_bytes, vector_payload=ctx.vector_payload)
        if not _sealed_counts_match_state(ctx, persisted_vectors, rows, committed_bytes):
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        if _logical_records_sha256(db) != ctx.seal["logical_records_sha256"]:
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()


def _validate_seal_payload(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    seal: Mapping[str, object],
    *,
    require_receipt_file: bool = True,
    manifest_payload: bytes | None = None,
    seal_payload: bytes | None = None,
    database_payload: bytes | None = None,
    vector_payload: bytes | None = None,
    database_fd: int | None = None,
) -> None:
    ctx = _SealValidationContext(
        paths=paths,
        identity=identity,
        seal=seal,
        require_receipt_file=require_receipt_file,
        manifest_payload=manifest_payload,
        seal_payload=seal_payload,
        database_payload=database_payload,
        vector_payload=vector_payload,
        database_fd=database_fd,
    )
    _validate_seal_header_and_identity(identity, seal)
    persisted_vectors = _validate_seal_files_and_digests(ctx)
    _validate_sealed_db_and_logical_records(ctx, persisted_vectors)


def _require_finalization_marker_present(store: VideoStore) -> None:
    try:
        marker = _read_finalization_intent(store)
    except ValueError as exc:
        if str(exc) != "VIDEO_FINALIZATION_ALREADY_STARTED":
            raise
        return
    if marker is None:
        raise ValueError("VIDEO_FINALIZATION_INTENT_MISSING")


def _checkpoint_and_fsync_finalizing_store(
    store: VideoStore,
    paths: VideoRevisionPaths,
) -> tuple[int, int]:
    conn = store.require_writer()
    rows, committed_bytes = _video_committed_counts(conn)
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    _require_video_geometry(rows, committed_bytes, row_width)
    _validate_complete_revision(store, rows, committed_bytes)
    if store.paths.vectors.stat().st_size != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_MISMATCH_AT_SEAL")
    checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if not _is_clean_wal_checkpoint(checkpoint):
        raise ValueError("VIDEO_SQLITE_CHECKPOINT_FAILED")
    store.close()
    sidecars = [Path(str(paths.database) + suffix) for suffix in ("-wal", "-shm", "-journal")]
    if any(sidecar.exists() and sidecar.stat().st_size for sidecar in sidecars):
        raise ValueError("VIDEO_SQLITE_SIDECAR_REMAINS")
    for target in (paths.database, paths.vectors):
        fd = os.open(target, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    _sync_parent(paths.database)
    return rows, committed_bytes


def _build_seal_receipt_record(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    rows: int,
    committed_bytes: int,
) -> dict[str, object]:
    ro = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    ro.row_factory = sqlite3.Row
    try:
        logical_sha = _logical_records_sha256(ro)
    finally:
        ro.close()
    return {
        "schema_id": "vip07.video-seal-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": logical_sha,
        "sqlite_file_sha256": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vector_file_sha256": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "vector_dimension": identity.space["dimension"],
        "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
        "committed_window_count": rows,
        "committed_vector_bytes": committed_bytes,
        "coverage_state": "COMPLETE",
        "qualification_mode": identity.generation["qualification_mode"],
    }


def resume_video_finalization(paths: VideoRevisionPaths, identity: VideoIdentity) -> dict[str, object]:
    if paths.seal_receipt.is_file():
        from persistent_local_index.storage import WriterLock

        with WriterLock(paths.lock):
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
        return receipt
    with open_video_revision(paths, identity, create=False, _allow_finalization=True) as store:
        _require_finalization_marker_present(store)
        if paths.seal_receipt.exists():
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
            return receipt
        rows, committed_bytes = _checkpoint_and_fsync_finalizing_store(store, paths)
        receipt = _build_seal_receipt_record(paths, identity, rows, committed_bytes)
        payload = canonical_json_bytes(receipt)
        _validate_seal_payload(paths, identity, receipt, require_receipt_file=False)
        _write_new_file(paths.seal_receipt, payload)
        _sync_parent(paths.seal_receipt)
        return receipt


@dataclass(frozen=True)
class AdmissionTrustExpectation:
    video_generation_id: str
    video_revision_id: str
    admission_receipt_sha256: str
    provisional_qualification: bool = False
    expected_qualification_mode: str = "SYNTHETIC"


@dataclass(frozen=True)
class PilotAdmissionTrustExpectation:
    """Separate reader capability for a pilot-only post-build admission receipt."""

    video_generation_id: str
    video_revision_id: str
    admission_receipt_sha256: str
    build_authority_sha256: str


@dataclass(frozen=True)
class ActualPilotAdmissionTrustExpectation:
    """Current verifier inputs for the separately scoped actual-pilot reader."""

    video_generation_id: str
    video_revision_id: str
    admission_receipt_sha256: str
    operational_authorization: object
    operational_authority_verifier: object


@dataclass(frozen=True)
class AdmissionDecision:
    decision: str
    trusted_authorization_ref: str


def _admission_receipt_sha256(receipt: Mapping[str, object]) -> str:
    return _domain_sha(_VIDEO_ADMISSION_RECEIPT_DOMAIN, canonical_json_bytes(dict(receipt)))


def _pilot_admission_receipt_sha256(receipt: Mapping[str, object]) -> str:
    return _domain_sha(_PILOT_ADMISSION_RECEIPT_DOMAIN, canonical_json_bytes(dict(receipt)))


def _actual_pilot_admission_receipt_sha256(receipt: Mapping[str, object]) -> str:
    return _domain_sha(_ACTUAL_PILOT_ADMISSION_RECEIPT_DOMAIN, canonical_json_bytes(dict(receipt)))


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


def _read_build_evidence_file(path: Path) -> bytes:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("ORDINARY_BUILD_EVIDENCE_NOT_REGULAR")
        chunks: list[bytes] = []
        while chunk := os.read(fd, 1024 * 1024):
            chunks.append(chunk)
        after = os.fstat(fd)
        before_sig = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
        after_sig = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
        if before_sig != after_sig:
            raise ValueError("ORDINARY_BUILD_EVIDENCE_CHANGED_DURING_READ")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _ordinary_evidence_matches_output_scope(
    evidence: Any,
    output_scope: Any,
    source_rights: Any,
    digests: tuple[str, str],
) -> bool:
    expected_inventory_sha, seal_raw_sha = digests
    record = dict(evidence.to_mapping())
    expected_pairs = (
        (evidence.sha256, output_scope.build_evidence_sha256),
        (record["classification"], "OPERATIONAL"),
        (record["terminal_disposition"], "SUCCEEDED"),
        (record["constructor_count"], 1),
        (record["source_id"], output_scope.source_id),
        (record["source_revision"], output_scope.source_revision),
        (record["source_rights_sha256"], output_scope.source_rights_grant_sha256),
        (record["source_rights_trust_config_sha256"], source_rights.trust_config_sha256),
        (record["source_rights_trust_status_sha256"], source_rights.status_sha256),
        (record["attempt_id"], output_scope.build_attempt_id),
        (record["generation_id"], output_scope.generation_id),
        (record["revision_id"], output_scope.revision_id),
        (record["output_inventory_sha256"], output_scope.output_inventory_sha256),
        (record["output_inventory_sha256"], expected_inventory_sha),
        (record["seal_raw_sha256"], output_scope.seal_sha256),
        (record["seal_raw_sha256"], seal_raw_sha),
        (record["model_inventory_sha256"], output_scope.model_inventory_sha256),
        (record["weights_sha256"], output_scope.weights_sha256),
        (record["processor_digest"], output_scope.processor_digest),
        (record["runtime_lock_sha256"], output_scope.runtime_lock_sha256),
        (record["effective_modality_config_sha256"], output_scope.effective_modality_config_sha256),
        (record["video_profile_fingerprint"], output_scope.profile_fingerprint),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _verify_ordinary_reservation_and_claim_records(record: Mapping[str, Any]) -> None:
    from vip_fvs.ordinary_v2_build_authority import _RESERVATION_ROOT, _checked_reservation_root

    reservation_root = _checked_reservation_root(_RESERVATION_ROOT, create=False)
    reservation_id = record["derived_reservation_id"]
    reservation_path, claim_path = _ordinary_build_reservation_locators(reservation_root, reservation_id)
    reservation_raw = _read_build_evidence_file(reservation_path)
    claim_raw = _read_build_evidence_file(claim_path)
    reservation_record = parse_canonical_json(reservation_raw)
    claim_record = parse_canonical_json(claim_raw)
    expected_reservation = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1",
        "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id,
        "signed_reservation_id": record["signed_reservation_id"],
        "release_sha256": record["release_sha256"],
        "trust_config_sha256": record["build_trust_config_sha256"],
        "status_sha256": record["build_trust_status_sha256"],
        "attempt_id": record["attempt_id"],
        "issuer_ref": reservation_record.get("issuer_ref"),
        "grant_id": reservation_record.get("grant_id"),
        "reserved_at": reservation_record.get("reserved_at"),
        "test_only": False,
    }
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1",
        "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id,
        "release_sha256": record["release_sha256"],
        "attempt_id": record["attempt_id"],
        "binding_sha256": record["precall_binding_sha256"],
        "claimed_at": claim_record.get("claimed_at"),
        "test_only": False,
    }
    expected_pairs = (
        (record["reservation_record_sha256"], hashlib.sha256(reservation_raw).hexdigest()),
        (record["constructor_claim_sha256"], hashlib.sha256(claim_raw).hexdigest()),
        (reservation_record, expected_reservation),
        (claim_record, expected_claim),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("ORDINARY_BUILD_RESERVATION_OR_CONSTRUCTOR_CLAIM_MISMATCH")


def _verify_persisted_ordinary_build_evidence(
    paths: VideoRevisionPaths,
    output_scope: object,
    artifact_inventory: Mapping[str, str],
    seal_bytes: bytes,
    source_rights: object,
) -> None:
    """Reconcile versioned signed evidence to its exact persisted BUILD chain."""
    from vip_fvs.ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from vip_fvs.source_authority.contracts import OrdinaryV2OutputAttestationScopeV2

    if type(output_scope) is not OrdinaryV2OutputAttestationScopeV2:
        raise ValueError("ORDINARY_BUILD_OUTPUT_REQUIRES_VERSIONED_ATTESTATION")
    if type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL:
        raise ValueError("ORDINARY_BUILD_SOURCE_RIGHTS_PROOF_INVALID")
    if source_rights.test_only:
        raise ValueError("ORDINARY_BUILD_SOURCE_RIGHTS_PROOF_INVALID")
    raw = _read_build_evidence_file(paths.root / "ordinary-build-evidence.json")
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(parse_canonical_json(raw))
    digests = (
        hashlib.sha256(canonical_json_bytes(dict(artifact_inventory))).hexdigest(),
        hashlib.sha256(seal_bytes).hexdigest(),
    )
    if not _ordinary_evidence_matches_output_scope(evidence, output_scope, source_rights, digests):
        raise ValueError("ORDINARY_BUILD_EVIDENCE_SCOPE_OR_OUTPUT_MISMATCH")
    _verify_ordinary_reservation_and_claim_records(dict(evidence.to_mapping()))


def _connect_snapshot_fd(fd: int) -> sqlite3.Connection:
    """Retry transient descriptor opens without resolving the source path again."""
    uri = f"file:/dev/fd/{fd}?mode=ro&immutable=1"
    for delay in (0.01, 0.03):
        try:
            return sqlite3.connect(uri, uri=True)
        except sqlite3.OperationalError as exc:
            if getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_CANTOPEN:
                raise
            time.sleep(delay)
    return sqlite3.connect(uri, uri=True)


def _open_video_database_snapshot(fd: int) -> sqlite3.Connection:
    os.lseek(fd, 0, os.SEEK_SET)
    connection = _connect_snapshot_fd(fd)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _read_manifest_inventory_from_database(
    database: Path | sqlite3.Connection,
) -> tuple[dict[str, object], ...]:
    db = (
        database
        if isinstance(database, sqlite3.Connection)
        else sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True)
    )
    try:
        return tuple(
            dict(zip(_INVENTORY_FIELDS, row))
            for row in db.execute(
                "SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref "
                "FROM video_source_inventory ORDER BY inventory_ordinal"
            )
        )
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


def _read_manifest_coverage_from_database(
    database: Path | sqlite3.Connection,
) -> tuple[dict[str, object], ...]:
    db = (
        database
        if isinstance(database, sqlite3.Connection)
        else sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True)
    )
    try:
        db.row_factory = sqlite3.Row
        result = []
        for row in db.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
            item = dict(row)
            item["occurrence_bindings"] = tuple(
                dict(zip(_BINDING_FIELDS, binding))
                for binding in db.execute(
                    "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                    "FROM video_expected_occurrences WHERE expected_ordinal=? ORDER BY occurrence_id",
                    (row["expected_ordinal"],),
                )
            )
            result.append(item)
        return tuple(result)
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


def _read_inventory_and_coverage_from_snapshot(
    paths: VideoRevisionPaths,
    database_fd: int | None,
) -> tuple[tuple[dict[str, object], ...], tuple[dict[str, object], ...]]:
    connection = _open_video_database_snapshot(database_fd) if database_fd is not None else None
    source: Path | sqlite3.Connection = paths.database if connection is None else connection
    try:
        raw_inventory = _read_manifest_inventory_from_database(source)
        inventory = tuple(
            {key: row[key] for key in _INVENTORY_FIELDS}
            for row in sorted(raw_inventory, key=lambda row: int(row["inventory_ordinal"]))  # type: ignore[arg-type]
        )
        return inventory, _read_manifest_coverage_from_database(source)
    finally:
        if connection is not None:
            connection.close()


def _identity_from_persisted(
    paths: VideoRevisionPaths,
    generation_id: str,
    revision_id: str,
    *,
    manifest_payload: bytes | None = None,
    database_payload: bytes | None = None,
    database_fd: int | None = None,
) -> VideoIdentity:
    manifest = parse_canonical_json(
        paths.manifest.read_bytes() if manifest_payload is None else manifest_payload
    )
    if (manifest.get("video_generation_id"), manifest.get("video_revision_id")) != (generation_id, revision_id):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
    generation = manifest.get("generation")
    if type(generation) is not dict or set(generation) != set(_GENERATION_FIELDS):
        raise ValueError("VIDEO_GENERATION_FIELDS_INVALID")
    if database_payload is not None and database_fd is None:
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    inventory, coverage = _read_inventory_and_coverage_from_snapshot(paths, database_fd)
    identity = build_video_identity(VideoBuildSpec(
        space=manifest["space"],  # type: ignore[arg-type]
        policy=manifest["policy"],  # type: ignore[arg-type]
        runtime_identity=generation["runtime_identity"],
        declared_inventory=inventory,
        expected_coverage=coverage,
        revision_id=revision_id,
        qualification_mode=generation["qualification_mode"],
        video_storage_schema_version=generation["video_storage_schema_version"],
        processor_receipt_schema_id=generation["processor_receipt_schema_id"],
        seal_receipt_schema_id=generation["seal_receipt_schema_id"],
        admission_receipt_schema_id=generation["admission_receipt_schema_id"],
    ))
    if identity.manifest != manifest:
        raise ValueError("VIDEO_MANIFEST_IDENTITY_INVALID")
    return identity


def _require_admitted_decision(decision: object) -> AdmissionDecision:
    if type(decision) is not AdmissionDecision or decision.decision != "ADMITTED":
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    if not _is_nonempty_str(decision.trusted_authorization_ref):
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    return decision


def _write_idempotent_receipt_or_raise(
    receipt_path: Path,
    payload: bytes,
    conflict_error: Exception,
) -> None:
    if receipt_path.exists():
        if receipt_path.read_bytes() != payload:
            raise conflict_error
    else:
        _write_new_file(receipt_path, payload)


def _hash_four_sealed_artifacts(paths: VideoRevisionPaths) -> dict[str, str]:
    return {
        "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(paths.seal_receipt.read_bytes()).hexdigest(),
    }


def _load_and_verify_stored_seal(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    generation_id: str,
    revision_id: str,
) -> VideoIdentity:
    seal_bytes = paths.seal_receipt.read_bytes()
    stored_seal = parse_canonical_json(seal_bytes)
    if canonical_json_bytes(dict(seal)) != seal_bytes:
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
    identity = _identity_from_persisted(paths, generation_id, revision_id)
    _validate_seal_payload(paths, identity, stored_seal)
    return identity


def publish_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    decision: AdmissionDecision,
    expected_trust: AdmissionTrustExpectation,
) -> dict[str, object]:
    from persistent_local_index.storage import WriterLock

    checked_decision = _require_admitted_decision(decision)
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("VIDEO_REAL_MODE_CANNOT_RECEIVE_ORDINARY_ADMISSION")
    if (expected_trust.video_generation_id, expected_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id"),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        _load_and_verify_stored_seal(
            paths, seal, expected_trust.video_generation_id, expected_trust.video_revision_id,
        )
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": checked_decision.decision,
            "trusted_authorization_ref": checked_decision.trusted_authorization_ref,
        }
        if _admission_receipt_sha256(receipt) != expected_trust.admission_receipt_sha256:
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt


def record_provisional_real_eg2_qualification(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    trusted_authorization_ref: str,
) -> tuple[dict[str, object], str]:
    """Record a provisional REAL_EG2 qualification receipt; never grants ordinary ADMITTED."""
    from persistent_local_index.storage import WriterLock

    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_MODE_REQUIRED")
    if not _is_nonempty_str(trusted_authorization_ref):
        raise ValueError("VIDEO_PROVISIONAL_AUTH_REF_REQUIRED")
    with WriterLock(paths.lock):
        _load_and_verify_stored_seal(paths, seal, str(seal["generation_id"]), str(seal["revision_id"]))
        receipt = {
            "schema_id": "vip07.video-provisional-qualification-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": "PROVISIONAL_QUALIFICATION",
            "trusted_authorization_ref": trusted_authorization_ref,
        }
        payload = canonical_json_bytes(receipt)
        digest = _admission_receipt_sha256(receipt)
        if not paths.admission_receipt.exists():
            _write_new_file(paths.admission_receipt, payload)
        return receipt, digest


def publish_pilot_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    build_authority_sha256: str,
    trusted_authorization_ref: str,
) -> tuple[dict[str, object], str]:
    """Publish a distinct pilot-only receipt after the immutable seal exists."""
    _require_digest(build_authority_sha256, "PILOT_BUILD_AUTHORITY_SHA256")
    if not _is_nonempty_str(trusted_authorization_ref):
        raise ValueError("PILOT_TRUSTED_AUTHORIZATION_REF_INVALID")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("PILOT_ADMISSION_MODEL_FREE_ONLY")
    required = (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)
    if not all(file_path.is_file() for file_path in required):
        raise ValueError("PILOT_ADMISSION_SEALED_ARTIFACTS_MISSING")
    if parse_canonical_json(paths.seal_receipt.read_bytes()) != dict(seal):
        raise ValueError("PILOT_ADMISSION_SEAL_MISMATCH")
    receipt = {
        "schema_id": "vip07.pilot-video-admission-receipt.v1",
        "generation_id": seal["generation_id"],
        "revision_id": seal["revision_id"],
        "build_authority_sha256": build_authority_sha256,
        "artifact_inventory": _hash_four_sealed_artifacts(paths),
        "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "PILOT_ONLY_ADMITTED",
        "trusted_authorization_ref": trusted_authorization_ref,
    }
    digest = _pilot_admission_receipt_sha256(receipt)
    _write_idempotent_receipt_or_raise(
        paths.admission_receipt,
        canonical_json_bytes(receipt),
        ValueError("PILOT_ADMISSION_RECEIPT_CONFLICT"),
    )
    return receipt, digest


def _reconcile_actual_pilot_output_commitments(
    verified_authority: Mapping[str, object],
    observed_output: Mapping[str, object],
) -> dict[str, str]:
    """Keep the five R239/R240 commitments distinct and bind signed output to observed bytes."""
    observed_fields = {
        "observed_index_representation_sha256",
        "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    }
    if set(verified_authority) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    if set(observed_output) != observed_fields:
        raise ValueError("ACTUAL_PILOT_OBSERVED_OUTPUT_IDENTITY_INVALID")
    authority_claim_keys = (
        "runtime_representation_identity_sha256",
        "source_window_authorization_sha256",
        "output_evidence_sha256",
    )
    claims: dict[str, Any] = {key: verified_authority[key] for key in authority_claim_keys}
    claims.update(observed_output)
    checked = {key: _require_digest(val, "ACTUAL_PILOT_" + key.upper()) for key, val in claims.items()}
    if checked["output_evidence_sha256"] != checked["execution_output_evidence_sha256"]:
        raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    return checked


def _snapshot_row_matches_expected_coverage(row: Any, expected: Mapping[str, Any]) -> bool:
    if row.expected_ordinal != expected["expected_ordinal"]:
        return False
    coverage_fields = ("window_fingerprint",) + _WINDOW_METADATA_COORD_FIELDS
    if any(row.metadata.get(key) != expected[key] for key in coverage_fields):
        return False
    observed_bindings = tuple(
        sorted(
            (
                vars(item)["occurrence_id"],
                vars(item)["source_revision_id"],
                vars(item)["authorization_ref"],
                vars(item)["temporal_binding_sha256"],
            )
            for item in row.occurrence_bindings
        )
    )
    expected_bindings = tuple(
        sorted(
            (
                item["occurrence_id"],
                item["source_revision_id"],
                item["authorization_ref"],
                item["temporal_binding_sha256"],
            )
            for item in expected["occurrence_bindings"]
        )
    )
    return observed_bindings == expected_bindings


def _check_pilot_window_scope(
    payload: Mapping[str, Any],
    snapshot: "AdmittedVideoRevisionSnapshot",
    coverage: Sequence[Mapping[str, Any]],
) -> None:
    expected_windows = tuple(item["window_fingerprint"] for item in coverage)
    if tuple(payload.get("planned_index", {}).get("window_fingerprints", ())) != expected_windows:
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    ordered_records = sorted(snapshot.records, key=lambda row: row.expected_ordinal)
    observed_windows = tuple(record.metadata.get("window_fingerprint") for record in ordered_records)
    if observed_windows != expected_windows or len(snapshot.vectors) != len(snapshot.records):
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    if not all(_snapshot_row_matches_expected_coverage(r, e) for r, e in zip(ordered_records, coverage)):
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")


def _expected_pilot_source_assets(
    inventory: Sequence[Mapping[str, Any]],
) -> list[tuple[str, str, str]]:
    asset_map: dict[tuple[str, str], str] = {}
    for item in inventory:
        key = (item["source_sha256"], item["source_revision_id"])
        if key in asset_map and asset_map[key] != item["authorization_ref"]:
            raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
        asset_map[key] = item["authorization_ref"]
    return sorted((src, rev, ref) for (src, rev), ref in asset_map.items())


def _check_pilot_source_scope(
    payload: Mapping[str, Any],
    inventory: Sequence[Mapping[str, Any]],
    identity: Mapping[str, Any],
) -> None:
    expected_assets = _expected_pilot_source_assets(inventory)
    corpus = payload.get("corpus", {})
    assets = corpus.get("assets")
    if type(assets) not in (list, tuple) or corpus.get("declared_inventory_sha256") != identity["declared_inventory_sha256"]:
        raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
    observed_assets = sorted(
        (item.get("source_sha256"), item.get("source_revision_id"), item.get("authorization_ref"))
        for item in assets
    )
    if observed_assets != expected_assets:
        raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")


def _has_complete_snapshot_sections(
    snapshot: "AdmittedVideoRevisionSnapshot",
    generation: dict[str, object],
    inventory: tuple[Any, ...],
    coverage: tuple[Any, ...],
) -> bool:
    if not all((generation, inventory, coverage)):
        return False
    required_commitments = {"manifest", "database", "vectors", "seal", "admission"}
    return (
        set(snapshot.artifact_commitments) == required_commitments
        and set(snapshot.seal) == _SEAL_RECEIPT_FIELDS
    )


def _extract_authenticated_snapshot_sections(
    snapshot: "AdmittedVideoRevisionSnapshot",
) -> tuple[dict[str, object], tuple[Any, ...], tuple[Any, ...]]:
    generation = dict(snapshot.generation)
    inventory = tuple(_detached_json_value(item) for item in snapshot.declared_inventory)
    coverage = tuple(_detached_json_value(item) for item in snapshot.expected_coverage)
    if not _has_complete_snapshot_sections(snapshot, generation, inventory, coverage):
        raise ValueError("PILOT_BUILD_SNAPSHOT_EVIDENCE_INCOMPLETE")
    for value in snapshot.artifact_commitments.values():
        _require_digest(value, "PILOT_AUTHENTICATED_ARTIFACT_COMMITMENT")
    return generation, inventory, coverage


def _verify_pilot_build_payload_matches_snapshot(
    payload: Mapping[str, Any],
    snapshot: "AdmittedVideoRevisionSnapshot",
    sections: tuple[dict[str, object], tuple[Any, ...], tuple[Any, ...]],
) -> dict[str, object]:
    generation, inventory, coverage = sections
    identity = {
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "space_id": snapshot.video_space_id,
        "policy_id": generation.get("video_policy_id"),
        "declared_inventory_sha256": generation.get("declared_inventory_sha256"),
        "expected_coverage_sha256": generation.get("expected_coverage_sha256"),
    }
    gen_consistent = (
        generation.get("video_space_id") == snapshot.video_space_id
        and generation.get("runtime_identity") == snapshot.runtime_identity
    )
    if not gen_consistent or payload.get("planned_index", {}).get("identity") != identity:
        raise ValueError("PILOT_BUILD_INDEX_IDENTITY_MISMATCH")
    _check_pilot_source_scope(payload, inventory, identity)
    if payload.get("representation", {}).get("profile_fingerprint") != snapshot.runtime_identity:
        raise ValueError("PILOT_BUILD_REPRESENTATION_MISMATCH")
    policy = dict(snapshot.policy)
    sampling = payload.get("sampling", {})
    sampling_keys = ("window_construction_id", "sampling_policy_id", "sampling_policy_version")
    if any(sampling.get(key) != policy.get(key) for key in sampling_keys):
        raise ValueError("PILOT_BUILD_SAMPLING_POLICY_MISMATCH")
    _check_pilot_window_scope(payload, snapshot, coverage)
    return identity


def _reconcile_pilot_build_to_authenticated_snapshot(
    build_authority: object,
    snapshot: "AdmittedVideoRevisionSnapshot",
) -> dict[str, str]:
    """Reconcile an independently verified BUILD envelope with authenticated persisted bytes."""
    from vip_fvs.pilot_authority import PilotBuildAuthority

    if type(build_authority) is not PilotBuildAuthority or type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_BUILD_SNAPSHOT_RECONCILIATION_INPUT_INVALID")
    if snapshot._seal is not _ADMITTED_VIDEO_SNAPSHOT_SEAL:
        raise ValueError("PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED")
    if snapshot.authentication_sha256 != _authenticated_snapshot_digest(snapshot):
        raise ValueError("PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED")
    sections = _extract_authenticated_snapshot_sections(snapshot)
    identity = _verify_pilot_build_payload_matches_snapshot(build_authority.payload, snapshot, sections)
    _, inventory, coverage = sections
    canonical_artifact_inventory = {
        key: snapshot.artifact_commitments[key] for key in ("manifest", "database", "vectors", "seal")
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity=snapshot.runtime_identity,
        space=snapshot.space,
        policy=snapshot.policy,
        declared_inventory=inventory,
        expected_coverage=coverage,
        seal=snapshot.seal,
        artifact_inventory=canonical_artifact_inventory,
    )
    return {
        "build_authority_sha256": build_authority.digest,
        "observed_generation_id": snapshot.generation_id,
        "observed_revision_id": snapshot.revision_id,
        "observed_index_identity_sha256": hashlib.sha256(canonical_json_bytes(identity)).hexdigest(),
        "observed_inventory_coverage_sha256": observed["observed_inventory_coverage_sha256"],
        "execution_output_evidence_sha256": observed["execution_output_evidence_sha256"],
    }


def _invoke_pilot_authority_verifier(verifier: Any, authorization: object) -> Any:
    try:
        return verifier(authorization)
    except Exception as exc:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID") from exc


def _validate_verified_pilot_authority_mapping(verified: object) -> dict[str, object]:
    if not isinstance(verified, Mapping) or set(verified) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    for key in _ACTUAL_PILOT_AUTHORITY_FIELDS - {"authorization_ref"}:
        _require_digest(verified[key], "ACTUAL_PILOT_" + key.upper())
    if not _is_nonempty_str(verified["authorization_ref"]):
        raise ValueError("ACTUAL_PILOT_AUTHORIZATION_REF_INVALID")
    return dict(verified)


def _verify_actual_pilot_authority(authorization: object, verifier: object) -> dict[str, object]:
    from vip_fvs import pilot_authority

    if verifier is not pilot_authority.verify_actual_pilot_operational_authority:
        raise ValueError("ACTUAL_PILOT_TRUSTED_VERIFIER_REQUIRED")
    if type(authorization) is pilot_authority.VerifiedPilotOperationalRelease and authorization.test_only:
        _invoke_pilot_authority_verifier(verifier, authorization)
    if type(authorization) is not pilot_authority.VerifiedPilotOutputAttestation:
        raise ValueError("ACTUAL_PILOT_OUTPUT_ATTESTATION_REQUIRED")
    return _validate_verified_pilot_authority_mapping(
        _invoke_pilot_authority_verifier(verifier, authorization)
    )


def _reconcile_persisted_actual_pilot_artifacts(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    verified_authority: Mapping[str, object],
    output_evidence_sha256: str,
) -> tuple[dict[str, str], dict[str, str]]:
    if parse_canonical_json(paths.seal_receipt.read_bytes()) != dict(seal):
        raise ValueError("ACTUAL_PILOT_SEAL_MISMATCH")
    identity = _identity_from_persisted(paths, str(seal["generation_id"]), str(seal["revision_id"]))
    _validate_seal_payload(paths, identity, dict(seal))
    if identity.generation.get("qualification_mode") != "REAL_EG2":
        raise ValueError("ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED")
    inventory = _hash_four_sealed_artifacts(paths)
    observed = observed_pilot_artifact_identities(
        runtime_identity=str(identity.generation["runtime_identity"]),
        space=identity.space,
        policy=identity.policy,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        seal=seal,
        artifact_inventory=inventory,
    )
    reconciled = _reconcile_actual_pilot_output_commitments(verified_authority, observed)
    if (
        verified_authority["output_evidence_sha256"] != output_evidence_sha256
        or reconciled["execution_output_evidence_sha256"] != output_evidence_sha256
    ):
        raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    return inventory, reconciled


def publish_actual_pilot_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    operational_authorization: object,
    operational_authority_verifier: object,
    output_evidence_sha256: str,
) -> tuple[dict[str, object], str]:
    """Publish actual-pilot admission only after current operational verification."""
    from persistent_local_index.storage import WriterLock

    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED")
    _require_digest(output_evidence_sha256, "ACTUAL_PILOT_OUTPUT_EVIDENCE_SHA256")
    verified = _verify_actual_pilot_authority(operational_authorization, operational_authority_verifier)
    required = (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)
    if not all(file_path.is_file() for file_path in required):
        raise ValueError("ACTUAL_PILOT_SEALED_ARTIFACTS_MISSING")
    with WriterLock(paths.lock):
        inventory, reconciled = _reconcile_persisted_actual_pilot_artifacts(
            paths, seal, verified, output_evidence_sha256,
        )
        receipt = {
            "schema_id": "vip07.actual-pilot-video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "operational_authorization": verified,
            **reconciled,
            "artifact_inventory": inventory,
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE",
            "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
        }
        if set(receipt) != _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS:
            raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS_INVALID")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt, _actual_pilot_admission_receipt_sha256(receipt)


def _validate_real_eg2_representation_preconditions(
    representation_evidence: object,
    expected_profile_fingerprint: str,
) -> Any:
    from vip_fvs.local_semantic import RealEG2Profile
    from vip_fvs.representation_admission import (
        AdmissionDisposition,
        RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )

    if type(representation_evidence) is not RealEG2RepresentationEvidence:
        raise ValueError("REAL_EG2_REPRESENTATION_EVIDENCE_REQUIRED")
    profile = representation_evidence.profile
    if type(profile) is not RealEG2Profile or profile.representation_kind != "VIDEO_WINDOW":
        raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
    _require_digest(expected_profile_fingerprint, "REAL_EG2_PROFILE_FINGERPRINT")
    if (
        representation_evidence.expected_profile_fingerprint != expected_profile_fingerprint
        or profile.profile_fingerprint != expected_profile_fingerprint
    ):
        raise ValueError("VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    rep_decision = decide_real_eg2_representation_admission(representation_evidence)
    if rep_decision.disposition != AdmissionDisposition.VERIFIED_REUSE:
        raise ValueError(f"REAL_EG2_REPRESENTATION_NOT_VERIFIED:{rep_decision.reason}")
    _require_digest(
        representation_evidence.expected_receipt_sha256,
        "REAL_EG2_QUALIFICATION_RECEIPT_SHA256",
    )
    return representation_evidence


def _validate_real_eg2_trust_and_seal_preconditions(
    seal: Mapping[str, object],
    expected_trust: object,
) -> AdmissionTrustExpectation:
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", None) != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_ADMISSION_MODE_REQUIRED")
    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_MODE_REQUIRED")
    return expected_trust


def _identity_matches_real_eg2_profile(
    identity: VideoIdentity,
    profile: Any,
    expected_profile_fingerprint: str,
) -> bool:
    expected_pairs = (
        (identity.generation.get("runtime_identity"), expected_profile_fingerprint),
        (identity.space.get("model_identity"), profile.model_identity),
        (identity.space.get("processor_identity"), profile.processor_identity),
        (identity.space.get("encoder_contract_id"), profile.encoder_contract_id),
        (identity.space.get("dimension"), profile.dimension),
        (identity.space.get("normalization_tolerance"), profile.normalization_tolerance),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def publish_real_eg2_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    decision: AdmissionDecision,
    expected_trust: AdmissionTrustExpectation,
    *,
    representation_evidence: object,
    expected_profile_fingerprint: str,
) -> tuple[dict[str, object], str]:
    """Explicit generation-level admission for REAL_EG2 video revisions; never promotes provisional."""
    from persistent_local_index.storage import WriterLock

    checked_decision = _require_admitted_decision(decision)
    checked_trust = _validate_real_eg2_trust_and_seal_preconditions(seal, expected_trust)
    checked_rep = _validate_real_eg2_representation_preconditions(
        representation_evidence, expected_profile_fingerprint,
    )
    if (checked_trust.video_generation_id, checked_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id"),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    if checked_trust.admission_receipt_sha256 is not None:
        _require_digest(checked_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        identity = _load_and_verify_stored_seal(
            paths, seal, checked_trust.video_generation_id, checked_trust.video_revision_id,
        )
        if not _identity_matches_real_eg2_profile(identity, checked_rep.profile, expected_profile_fingerprint):
            raise ValueError("VIDEO_REAL_EG2_GENERATION_PROFILE_MISMATCH")
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": checked_decision.decision,
            "trusted_authorization_ref": checked_decision.trusted_authorization_ref,
            "qualification_mode": "REAL_EG2",
            "profile_fingerprint": expected_profile_fingerprint,
            "qualification_receipt_sha256": checked_rep.expected_receipt_sha256,
        }
        digest = _admission_receipt_sha256(receipt)
        if checked_trust.admission_receipt_sha256 is not None and digest != checked_trust.admission_receipt_sha256:
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt, digest


@dataclass(frozen=True)
class _OrdinaryV2ProofInputs:
    commitment: Any
    source_rights: Any
    output_evidence: Any
    source_rights_trust: object
    output_trust: object
    source_rights_expected_scope: object
    output_expected_scope: object
    now_utc: object


def _require_ordinary_v2_proof_types(
    inputs: _OrdinaryV2ProofInputs,
    denied_message: str,
) -> None:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1,
        OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence,
        VerifiedSourceRights,
    )

    if type(inputs.commitment) is not OrdinaryV2AdmissionCommitmentV1:
        raise OrdinaryV2AdmissionDenied(denied_message)
    if type(inputs.source_rights) is not VerifiedSourceRights:
        raise OrdinaryV2AdmissionDenied(denied_message)
    if type(inputs.output_evidence) is not VerifiedOrdinaryV2OutputEvidence:
        raise OrdinaryV2AdmissionDenied(denied_message)


def _verify_ordinary_v2_external_proofs_for_publish(
    inputs: _OrdinaryV2ProofInputs,
) -> tuple[Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied,
        require_ordinary_v2_commitment_matches_proofs,
        verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    _require_ordinary_v2_proof_types(
        inputs, "ordinary V2 admission requires verifier-issued external proofs",
    )
    if inputs.source_rights.test_only or inputs.output_evidence.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot publish ordinary V2 admission")
    commitment = inputs.commitment
    if (
        inputs.source_rights.envelope_sha256 != commitment.source_rights_grant_sha256
        or inputs.output_evidence.envelope_sha256 != commitment.output_attestation_sha256
    ):
        raise OrdinaryV2AdmissionDenied("ordinary V2 proof digest differs from independent expectation")
    verified_rights = verify_ordinary_v2_source_rights(
        inputs.source_rights.envelope_bytes,
        expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=inputs.source_rights_expected_scope,
        trust=inputs.source_rights_trust,
        now_utc=inputs.now_utc,
    )
    verified_output = verify_ordinary_v2_output_attestation(
        inputs.output_evidence.envelope_bytes,
        expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=inputs.output_expected_scope,
        trust=inputs.output_trust,
        now_utc=inputs.now_utc,
    )
    require_ordinary_v2_commitment_matches_proofs(commitment, verified_rights, verified_output)
    if verified_rights.test_only or verified_output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only trust cannot publish ordinary V2 admission")
    return verified_rights, verified_output


def _require_canonical_ordinary_v2_index_root(
    paths: VideoRevisionPaths,
    expected_root_id: str,
    mismatch_message: str,
) -> Path:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    index_root = paths.root.parents[2]
    try:
        canonical_index_root = index_root.resolve(strict=True)
    except OSError as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
    if str(index_root) != str(canonical_index_root) or str(canonical_index_root) != expected_root_id:
        raise OrdinaryV2AdmissionDenied(mismatch_message)
    return canonical_index_root


def _verify_ordinary_v2_candidate_revision(
    paths: VideoRevisionPaths,
    commitment: Any,
    verified_rights: Any,
    verified_output: Any,
) -> tuple[VideoIdentity, dict[str, object], dict[str, str]]:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    stored_seal_bytes = paths.seal_receipt.read_bytes()
    seal = parse_canonical_json(stored_seal_bytes)
    identity = _identity_from_persisted(paths, commitment.generation_id, commitment.revision_id)
    _require_canonical_ordinary_v2_index_root(
        paths, commitment.index_root_id, "candidate is not the exact ordinary V2 video revision",
    )
    is_v2_real_eg2 = (
        identity.generation.get("qualification_mode") == "REAL_EG2"
        and identity.generation.get("admission_receipt_schema_id") == "vip07.video-admission-receipt.v2"
    )
    if not is_v2_real_eg2:
        raise OrdinaryV2AdmissionDenied("candidate is not the exact ordinary V2 video revision")
    _validate_seal_payload(paths, identity, seal)
    artifact_inventory = {
        "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(stored_seal_bytes).hexdigest(),
    }
    output_scope = verified_output.payload.scope
    inventory_digest = hashlib.sha256(canonical_json_bytes(artifact_inventory)).hexdigest()
    expected_pairs = (
        (inventory_digest, output_scope.output_inventory_sha256),
        (artifact_inventory["seal"], output_scope.seal_sha256),
        (artifact_inventory["vectors"], commitment.vector_inventory_sha256),
        ((identity.video_generation_id, identity.video_revision_id), (commitment.generation_id, commitment.revision_id)),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise OrdinaryV2AdmissionDenied("sealed ordinary V2 artifacts differ from signed output evidence")
    try:
        _verify_persisted_ordinary_build_evidence(
            paths, output_scope, artifact_inventory, stored_seal_bytes, verified_rights,
        )
    except (OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied(
            "ordinary V2 BUILD completion evidence is missing or mismatched"
        ) from exc
    return identity, seal, artifact_inventory


def publish_ordinary_v2_video_admission(
    paths: VideoRevisionPaths,
    *,
    commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    now_utc: object,
) -> tuple[dict[str, object], str]:
    """Publish an ordinary V2 receipt only from separately pinned, production proofs."""
    from persistent_local_index.storage import WriterLock
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    inputs = _OrdinaryV2ProofInputs(
        commitment=commitment,
        source_rights=source_rights,
        output_evidence=output_evidence,
        source_rights_trust=source_rights_trust,
        output_trust=output_trust,
        source_rights_expected_scope=source_rights_expected_scope,
        output_expected_scope=output_expected_scope,
        now_utc=now_utc,
    )
    verified_rights, verified_output = _verify_ordinary_v2_external_proofs_for_publish(inputs)
    with WriterLock(paths.lock):
        identity, seal, artifact_inventory = _verify_ordinary_v2_candidate_revision(
            paths, inputs.commitment, verified_rights, verified_output,
        )
        receipt = {
            **{k: v for k, v in inputs.commitment.to_dict().items() if k != "admission_receipt_sha256"},
            "schema_id": "vip07.video-admission-receipt.v2",
            "output_inventory_sha256": verified_output.payload.scope.output_inventory_sha256,
            "artifact_inventory": artifact_inventory,
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(seal)),
            "immutable_manifest_sha256": identity.immutable_manifest_sha256,
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE",
            "decision": "ADMITTED",
        }
        if set(receipt) != _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS:
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission receipt schema mismatch")
        payload = canonical_json_bytes(receipt)
        digest = hashlib.sha256(payload).hexdigest()
        if digest != inputs.commitment.admission_receipt_sha256:
            raise OrdinaryV2AdmissionDenied("ordinary V2 receipt digest differs from independent expectation")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            payload,
            OrdinaryV2AdmissionDenied("ordinary V2 admission receipt conflict"),
        )
        return receipt, digest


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


@dataclass(frozen=True)
class _AdmissionModeFlags:
    allow_provisional: bool
    allow_pilot: bool
    allow_actual_pilot: bool
    allow_ordinary_v2: bool
    pilot: bool
    actual_pilot: bool
    personal_local: bool


@dataclass(frozen=True)
class _LoadedAdmittedPayloads:
    from_memory: bool
    manifest_bytes: bytes
    database_bytes: bytes
    vector_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    manifest: dict[str, object]
    seal: dict[str, object]
    admission: dict[str, object]


def _is_permitted_trust_expectation(
    expected_trust: object,
    allow_pilot: bool,
    allow_actual_pilot: bool,
    flags: tuple[bool, bool, bool],
) -> bool:
    pilot, actual_pilot, personal_local = flags
    if type(expected_trust) is AdmissionTrustExpectation or personal_local:
        return True
    if allow_pilot and pilot:
        return True
    return bool(allow_actual_pilot and actual_pilot)


def _admission_trust_flags(
    expected_trust: Any,
    allow_pilot: bool,
    allow_actual_pilot: bool,
) -> tuple[bool, bool, bool]:
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    pilot = type(expected_trust) is PilotAdmissionTrustExpectation
    actual_pilot = type(expected_trust) is ActualPilotAdmissionTrustExpectation
    personal_local = type(expected_trust) is PersonalLocalAdmissionTrustExpectation
    if not _is_permitted_trust_expectation(
        expected_trust, allow_pilot, allow_actual_pilot, (pilot, actual_pilot, personal_local),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if type(expected_trust.video_generation_id) is not str or type(expected_trust.video_revision_id) is not str:
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_INVALID")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    return pilot, actual_pilot, personal_local


def _check_admission_paths(
    paths: VideoRevisionPaths,
    expected_trust: Any,
    payloads: Mapping[str, bytes] | None,
) -> None:
    expected_paths = video_revision_paths(
        paths.root.parents[2], expected_trust.video_generation_id, expected_trust.video_revision_id,
    )
    if expected_paths.root != paths.root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    if payloads is None:
        if not all(p.is_file() for p in (paths.manifest, paths.database, paths.vectors)):
            raise ValueError("VIDEO_REVISION_INCOMPLETE")
        if not all(p.is_file() for p in (paths.seal_receipt, paths.admission_receipt)):
            raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    _require_no_sqlite_sidecars(paths.database, "VIDEO_READONLY_SQLITE_SIDECAR_PRESENT")


def _load_admitted_payload_bundle(
    paths: VideoRevisionPaths,
    payloads: Mapping[str, bytes] | None,
) -> _LoadedAdmittedPayloads:
    try:
        manifest_bytes = paths.manifest.read_bytes() if payloads is None else payloads["manifest"]
        database_bytes = paths.database.read_bytes() if payloads is None else payloads["database"]
        vector_bytes = paths.vectors.read_bytes() if payloads is None else payloads["vectors"]
        seal_bytes = paths.seal_receipt.read_bytes() if payloads is None else payloads["seal"]
        admission_bytes = paths.admission_receipt.read_bytes() if payloads is None else payloads["admission"]
        return _LoadedAdmittedPayloads(
            from_memory=payloads is not None,
            manifest_bytes=manifest_bytes,
            database_bytes=database_bytes,
            vector_bytes=vector_bytes,
            seal_bytes=seal_bytes,
            admission_bytes=admission_bytes,
            manifest=parse_canonical_json(manifest_bytes),
            seal=parse_canonical_json(seal_bytes),
            admission=parse_canonical_json(admission_bytes),
        )
    except ValueError as exc:
        raise ValueError("VIDEO_ADMISSION_RECORD_INVALID") from exc


def _compute_expected_admission_digest(
    admission: Mapping[str, object],
    flags: _AdmissionModeFlags,
) -> str:
    if flags.allow_ordinary_v2:
        return hashlib.sha256(canonical_json_bytes(admission)).hexdigest()
    if flags.actual_pilot or flags.personal_local:
        return _actual_pilot_admission_receipt_sha256(admission)
    if flags.pilot:
        return _pilot_admission_receipt_sha256(admission)
    return _admission_receipt_sha256(admission)


def _resolve_expected_qualification_mode(
    expected_trust: Any,
    flags: _AdmissionModeFlags,
) -> str:
    if any((flags.allow_ordinary_v2, flags.actual_pilot, flags.personal_local)):
        mode = "REAL_EG2"
    elif flags.pilot:
        mode = "SYNTHETIC"
    elif flags.allow_provisional:
        mode = "REAL_EG2"
    else:
        mode = getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC")
    if mode not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    if not flags.allow_provisional and getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    return mode


def _expected_admission_key_set(
    flags: _AdmissionModeFlags,
    expected_mode: str,
) -> frozenset[str]:
    if flags.allow_ordinary_v2:
        return _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS
    if flags.actual_pilot or flags.personal_local:
        return _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS
    if flags.pilot:
        return _PILOT_ADMISSION_RECEIPT_FIELDS
    is_standard_real_eg2 = (not flags.allow_provisional) and (expected_mode == "REAL_EG2")
    if is_standard_real_eg2:
        return _BASE_ADMISSION_RECEIPT_FIELDS | _REAL_EG2_EXTRA_ADMISSION_FIELDS
    return _BASE_ADMISSION_RECEIPT_FIELDS


def _check_admission_keys(
    seal: Mapping[str, object],
    admission: Mapping[str, object],
    expected_mode: str,
    expected_admission_keys: frozenset[str] | set[str],
) -> None:
    if set(seal) != _SEAL_RECEIPT_FIELDS or set(admission) != set(expected_admission_keys):
        raise ValueError("VIDEO_ADMISSION_RECORD_FIELDS_INVALID")
    if seal.get("schema_id") != "vip07.video-seal-receipt.v1" or seal.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")


def _check_ordinary_receipt(admission: Mapping[str, object]) -> None:
    expected = ("vip07.video-admission-receipt.v2", "ADMITTED", "COMPLETE", "direct-modality-v2")
    actual = (
        admission.get("schema_id"),
        admission.get("decision"),
        admission.get("coverage_state"),
        admission.get("representation_version"),
    )
    if actual != expected:
        raise ValueError("VIDEO_ORDINARY_V2_ADMISSION_RECEIPT_INVALID")


def _check_provisional_receipt(admission: Mapping[str, object]) -> None:
    expected = ("vip07.video-provisional-qualification-receipt.v1", "PROVISIONAL_QUALIFICATION", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or not admission.get("trusted_authorization_ref"):
        raise ValueError("VIDEO_PROVISIONAL_RECEIPT_INVALID")


def _check_pilot_receipt(admission: Mapping[str, object], expected_trust: Any) -> None:
    expected = (
        "vip07.pilot-video-admission-receipt.v1",
        "PILOT_ONLY_ADMITTED",
        "COMPLETE",
        expected_trust.build_authority_sha256,
    )
    actual = (
        admission.get("schema_id"),
        admission.get("decision"),
        admission.get("coverage_state"),
        admission.get("build_authority_sha256"),
    )
    if actual != expected:
        raise ValueError("VIDEO_PILOT_ADMISSION_RECEIPT_INVALID")


def _has_valid_personal_historical_header(
    admission: Mapping[str, object],
    operational_identity: object,
) -> bool:
    expected = ("vip07.actual-pilot-video-admission-receipt.v1", "ACTUAL_PILOT_ONLY_ADMITTED", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or type(operational_identity) is not dict:
        return False
    return set(operational_identity) == _ACTUAL_PILOT_AUTHORITY_FIELDS


def _personal_historical_digests_align(
    admission: Mapping[str, object],
    operational_identity: Mapping[str, object],
) -> bool:
    expected_pairs = (
        (operational_identity.get("output_evidence_sha256"), admission.get("output_evidence_sha256")),
        (admission.get("execution_output_evidence_sha256"), admission.get("output_evidence_sha256")),
        (
            operational_identity.get("runtime_representation_identity_sha256"),
            admission.get("runtime_representation_identity_sha256"),
        ),
        (
            operational_identity.get("source_window_authorization_sha256"),
            admission.get("source_window_authorization_sha256"),
        ),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _check_personal_receipt(admission: Mapping[str, object]) -> None:
    operational_identity = admission.get("operational_authorization")
    if not _has_valid_personal_historical_header(admission, operational_identity):
        raise ValueError("PERSONAL_LOCAL_HISTORICAL_ADMISSION_INVALID")
    assert isinstance(operational_identity, dict)
    top_digest_keys = (
        "output_evidence_sha256",
        "execution_output_evidence_sha256",
        "runtime_representation_identity_sha256",
        "source_window_authorization_sha256",
    )
    for key in top_digest_keys:
        _require_digest(admission.get(key), "PERSONAL_LOCAL_" + key.upper())
    for key in _ACTUAL_PILOT_AUTHORITY_FIELDS - {"authorization_ref"}:
        _require_digest(operational_identity.get(key), "PERSONAL_LOCAL_ORIGINAL_" + key.upper())
    if not _personal_historical_digests_align(admission, operational_identity):
        raise ValueError("PERSONAL_LOCAL_HISTORICAL_EVIDENCE_IDENTITY_MISMATCH")


def _check_actual_pilot_receipt(
    expected_trust: Any,
    admission: Mapping[str, object],
) -> dict[str, object]:
    verified_authority = _verify_actual_pilot_authority(
        expected_trust.operational_authorization, expected_trust.operational_authority_verifier,
    )
    expected_pairs = (
        (admission.get("schema_id"), "vip07.actual-pilot-video-admission-receipt.v1"),
        (admission.get("decision"), "ACTUAL_PILOT_ONLY_ADMITTED"),
        (admission.get("coverage_state"), "COMPLETE"),
        (admission.get("operational_authorization"), verified_authority),
        (
            admission.get("runtime_representation_identity_sha256"),
            verified_authority["runtime_representation_identity_sha256"],
        ),
        (
            admission.get("source_window_authorization_sha256"),
            verified_authority["source_window_authorization_sha256"],
        ),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("VIDEO_ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")
    _require_digest(admission.get("output_evidence_sha256"), "ACTUAL_PILOT_OUTPUT_EVIDENCE_SHA256")
    _require_digest(
        admission.get("execution_output_evidence_sha256"),
        "ACTUAL_PILOT_EXECUTION_OUTPUT_EVIDENCE_SHA256",
    )
    return verified_authority


def _check_standard_admission_receipt(
    admission: Mapping[str, object],
    expected_mode: str,
) -> None:
    expected = ("vip07.video-admission-receipt.v1", "ADMITTED", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or not admission.get("trusted_authorization_ref"):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")
    if expected_mode == "REAL_EG2" and admission.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")


def _validate_admission_receipt_by_mode(
    expected_trust: Any,
    admission: Mapping[str, object],
    flags: _AdmissionModeFlags,
    expected_mode: str,
) -> dict[str, object] | None:
    verified_authority: dict[str, object] | None = None
    if flags.actual_pilot:
        verified_authority = _check_actual_pilot_receipt(expected_trust, admission)
    elif flags.personal_local:
        _check_personal_receipt(admission)
    elif flags.pilot:
        _check_pilot_receipt(admission, expected_trust)
    elif flags.allow_provisional:
        _check_provisional_receipt(admission)
    elif flags.allow_ordinary_v2:
        _check_ordinary_receipt(admission)
    else:
        _check_standard_admission_receipt(admission, expected_mode)
    requires_auth_ref_str = not any((flags.actual_pilot, flags.personal_local, flags.allow_ordinary_v2))
    if requires_auth_ref_str and type(admission.get("trusted_authorization_ref")) is not str:
        raise ValueError("VIDEO_ADMISSION_RECEIPT_FIELDS_INVALID")
    if type(admission.get("decision")) is not str or type(admission.get("coverage_state")) is not str:
        raise ValueError("VIDEO_ADMISSION_RECEIPT_FIELDS_INVALID")
    return verified_authority


def _check_manifest_identity(manifest: Mapping[str, object], expected_trust: Any) -> None:
    if (manifest.get("video_generation_id"), manifest.get("video_revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id,
    ):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
    if set(manifest) != _MANIFEST_TOP_LEVEL_FIELDS or manifest.get("schema_id") != "vip07.video-manifest.v1":
        raise ValueError("VIDEO_MANIFEST_FIELDS_INVALID")
    generation = manifest.get("generation")
    is_valid_gen = (
        type(generation) is dict
        and set(generation) == set(_GENERATION_FIELDS)
        and generation.get("schema_id") == "vip07.video-generation.v1"
    )
    if not is_valid_gen:
        raise ValueError("VIDEO_GENERATION_FIELDS_INVALID")


def _check_runtime_profile(
    admission: Mapping[str, object],
    identity: VideoIdentity,
    paths: VideoRevisionPaths,
    allow_ordinary_v2: bool,
) -> None:
    _require_digest(admission.get("profile_fingerprint"), "REAL_EG2_PROFILE_FINGERPRINT")
    if identity.generation.get("runtime_identity") != admission.get("profile_fingerprint"):
        raise ValueError("VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    if allow_ordinary_v2:
        _require_digest(admission.get("model_inventory_sha256"), "ORDINARY_V2_MODEL_INVENTORY_SHA256")
        _require_digest(admission.get("weights_sha256"), "ORDINARY_V2_WEIGHTS_SHA256")
        _require_digest(admission.get("processor_digest"), "ORDINARY_V2_PROCESSOR_DIGEST")
        if admission.get("index_root_id") != str(paths.root.parents[2]):
            raise ValueError("VIDEO_ORDINARY_V2_INDEX_ROOT_MISMATCH")
    else:
        _require_digest(admission.get("qualification_receipt_sha256"), "REAL_EG2_QUALIFICATION_RECEIPT_SHA256")


def _check_seal_fields(
    seal: Mapping[str, object],
    identity: VideoIdentity,
    expected_trust: Any,
) -> None:
    if (seal.get("generation_id"), seal.get("revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id,
    ):
        raise ValueError("VIDEO_SEAL_IDENTITY_MISMATCH")
    expected_seal_fields = {
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "vector_dimension": identity.space["dimension"],
        "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
        "coverage_state": "COMPLETE",
        "qualification_mode": identity.generation["qualification_mode"],
    }
    if any(seal.get(k) != v or type(seal.get(k)) is not type(v) for k, v in expected_seal_fields.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    for key in ("committed_window_count", "committed_vector_bytes"):
        val = seal.get(key)
        if type(val) is not int or val < 0:
            raise ValueError("VIDEO_SEAL_COUNT_INVALID")
    for key in ("logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256"):
        _require_digest(seal.get(key), f"SEAL_{key.upper()}")


def _check_admission_identity(
    admission: Mapping[str, object],
    identity: VideoIdentity,
    seal: Mapping[str, object],
) -> None:
    actual = (
        admission.get("generation_id"),
        admission.get("revision_id"),
        admission.get("immutable_manifest_sha256"),
        admission.get("logical_records_sha256"),
        admission.get("coverage_state"),
    )
    expected = (
        identity.video_generation_id,
        identity.video_revision_id,
        identity.immutable_manifest_sha256,
        seal.get("logical_records_sha256"),
        "COMPLETE",
    )
    if actual != expected:
        raise ValueError("VIDEO_ADMISSION_IDENTITY_INVALID")
    if _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(seal)) != admission.get("seal_receipt_sha256"):
        raise ValueError("VIDEO_SEAL_RECEIPT_DIGEST_MISMATCH")


def _verify_loaded_artifact_inventory(
    loaded: _LoadedAdmittedPayloads,
    allow_ordinary_v2: bool,
) -> dict[str, str]:
    inventory = loaded.admission.get("artifact_inventory")
    actual_inventory = {
        "manifest": hashlib.sha256(loaded.manifest_bytes).hexdigest(),
        "database": hashlib.sha256(loaded.database_bytes).hexdigest(),
        "vectors": hashlib.sha256(loaded.vector_bytes).hexdigest(),
        "seal": hashlib.sha256(loaded.seal_bytes).hexdigest(),
    }
    if type(inventory) is not dict or inventory != actual_inventory:
        raise ValueError("VIDEO_ADMITTED_ARTIFACT_INVENTORY_MISMATCH")
    if allow_ordinary_v2:
        inv_sha = hashlib.sha256(canonical_json_bytes(actual_inventory)).hexdigest()
        if inv_sha != loaded.admission.get("output_inventory_sha256"):
            raise ValueError("VIDEO_ORDINARY_V2_OUTPUT_INVENTORY_MISMATCH")
    return actual_inventory


def _check_personal_anchor(
    expected_trust: Any,
    actual_inventory: Mapping[str, str],
    identity: VideoIdentity,
    admission: Mapping[str, object],
) -> None:
    expected_pairs = (
        (dict(actual_inventory), expected_trust.artifact_commitments),
        (expected_trust.video_generation_id, identity.video_generation_id),
        (expected_trust.video_revision_id, identity.video_revision_id),
        (expected_trust.model_identity, identity.generation.get("runtime_identity")),
        (admission.get("runtime_representation_identity_sha256"), expected_trust.model_identity),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("PERSONAL_LOCAL_INDEX_ANCHOR_MISMATCH")


def _verify_actual_pilot_admitted_commitments(
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    actual_inventory: Mapping[str, str],
    verified_authority: Mapping[str, object],
) -> None:
    observed = observed_pilot_artifact_identities(
        runtime_identity=str(identity.generation["runtime_identity"]),
        space=identity.space,
        policy=identity.policy,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        seal=loaded.seal,
        artifact_inventory=actual_inventory,
    )
    reconciled = _reconcile_actual_pilot_output_commitments(verified_authority, observed)
    if any(loaded.admission.get(key) != value for key, value in reconciled.items()):
        raise ValueError("VIDEO_ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")


def _validate_admitted_sealed_database(
    paths: VideoRevisionPaths,
    database_fd: int | None,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
) -> None:
    db = (
        _open_video_database_snapshot(database_fd)
        if database_fd is not None
        else sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    )
    db.row_factory = sqlite3.Row
    seal = loaded.seal
    try:
        state = db.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
        rows, committed_vector_bytes = _video_committed_counts(db)
        row_width = int(seal["vector_dimension"]) * 4  # type: ignore[arg-type]
        _require_video_geometry(rows, committed_vector_bytes, row_width)
        state_tuple = (state["qualification_mode"], rows, committed_vector_bytes)
        expected_tuple = (
            identity.generation["qualification_mode"],
            seal["committed_window_count"],
            seal["committed_vector_bytes"],
        )
        if state_tuple != expected_tuple:
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        store = VideoStore(paths, identity, db, object())
        _validate_complete_revision(
            store,
            rows,
            committed_vector_bytes,
            vector_payload=loaded.vector_bytes if loaded.from_memory else None,
        )
        observed_len = len(loaded.vector_bytes) if loaded.from_memory else paths.vectors.stat().st_size
        expected_len = rows * int(identity.space["dimension"]) * 4  # type: ignore[arg-type]
        if observed_len != committed_vector_bytes or committed_vector_bytes != expected_len:
            raise ValueError("VIDEO_SEALED_VECTOR_LENGTH_MISMATCH")
        if _logical_records_sha256(db) != seal.get("logical_records_sha256"):
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()


def _verify_captured_payload_digests(loaded: _LoadedAdmittedPayloads) -> None:
    # The bytes captured at admission must still match the seal even when
    # the independent validation above reads the live filesystem.
    db_ok = hashlib.sha256(loaded.database_bytes).hexdigest() == loaded.seal.get("sqlite_file_sha256")
    vec_ok = hashlib.sha256(loaded.vector_bytes).hexdigest() == loaded.seal.get("vector_file_sha256")
    if not db_ok or not vec_ok:
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")


def _validate_admitted_seal(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    database_fd: int | None,
) -> None:
    snapshot = loaded if loaded.from_memory else None
    _validate_seal_payload(
        paths,
        identity,
        loaded.seal,
        manifest_payload=snapshot.manifest_bytes if snapshot is not None else None,
        seal_payload=snapshot.seal_bytes if snapshot is not None else None,
        database_payload=snapshot.database_bytes if snapshot is not None else None,
        vector_payload=snapshot.vector_bytes if snapshot is not None else None,
        database_fd=database_fd,
    )


def _verify_admitted_identity_and_seal_chain(
    paths: VideoRevisionPaths,
    expected_trust: Any,
    loaded: _LoadedAdmittedPayloads,
    ctx: tuple[_AdmissionModeFlags, str, int | None],
) -> VideoIdentity:
    flags, expected_mode, database_fd = ctx
    _check_manifest_identity(loaded.manifest, expected_trust)
    identity = _identity_from_persisted(
        paths,
        expected_trust.video_generation_id,
        expected_trust.video_revision_id,
        manifest_payload=loaded.manifest_bytes if loaded.from_memory else None,
        database_payload=loaded.database_bytes if loaded.from_memory else None,
        database_fd=database_fd,
    )
    if identity.generation.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_GENERATION_MODE_MISMATCH")
    needs_profile_check = (
        expected_mode == "REAL_EG2"
        and not any((flags.allow_provisional, flags.actual_pilot, flags.personal_local))
    )
    if needs_profile_check:
        _check_runtime_profile(loaded.admission, identity, paths, flags.allow_ordinary_v2)
    if _domain_sha(_VIDEO_MANIFEST_DOMAIN, canonical_json_bytes(loaded.manifest)) != loaded.seal.get("immutable_manifest_sha256"):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    _validate_admitted_seal(paths, identity, loaded, database_fd)
    _check_seal_fields(loaded.seal, identity, expected_trust)
    _check_admission_identity(loaded.admission, identity, loaded.seal)
    _verify_captured_payload_digests(loaded)
    return identity


def _verify_admitted_inventory_and_anchors(
    expected_trust: Any,
    identity: VideoIdentity,
    loaded: _LoadedAdmittedPayloads,
    flags_and_authority: tuple[_AdmissionModeFlags, dict[str, object] | None],
) -> None:
    flags, verified_authority = flags_and_authority
    if not any((flags.pilot, flags.actual_pilot, flags.personal_local, flags.allow_ordinary_v2)):
        return
    actual_inventory = _verify_loaded_artifact_inventory(loaded, flags.allow_ordinary_v2)
    if flags.personal_local:
        _check_personal_anchor(expected_trust, actual_inventory, identity, loaded.admission)
    if flags.actual_pilot:
        assert verified_authority is not None
        _verify_actual_pilot_admitted_commitments(
            identity, loaded, actual_inventory, verified_authority,
        )


def _verify_admitted_video_revision_snapshot(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
    payloads: Mapping[str, bytes] | None = None,
    *,
    database_fd: int | None = None,
    allow_provisional: bool = False,
    allow_pilot: bool = False,
    allow_actual_pilot: bool = False,
    allow_ordinary_v2: bool = False,
) -> dict[str, object]:
    pilot, actual_pilot, personal_local = _admission_trust_flags(
        expected_trust, allow_pilot, allow_actual_pilot,
    )
    flags = _AdmissionModeFlags(
        allow_provisional=allow_provisional,
        allow_pilot=allow_pilot,
        allow_actual_pilot=allow_actual_pilot,
        allow_ordinary_v2=allow_ordinary_v2,
        pilot=pilot,
        actual_pilot=actual_pilot,
        personal_local=personal_local,
    )
    _check_admission_paths(paths, expected_trust, payloads)
    loaded = _load_admitted_payload_bundle(paths, payloads)
    if _compute_expected_admission_digest(loaded.admission, flags) != expected_trust.admission_receipt_sha256:
        raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
    expected_mode = _resolve_expected_qualification_mode(expected_trust, flags)
    _check_admission_keys(
        loaded.seal, loaded.admission, expected_mode, _expected_admission_key_set(flags, expected_mode),
    )
    verified_authority = _validate_admission_receipt_by_mode(
        expected_trust, loaded.admission, flags, expected_mode,
    )
    identity = _verify_admitted_identity_and_seal_chain(
        paths, expected_trust, loaded, (flags, expected_mode, database_fd),
    )
    _verify_admitted_inventory_and_anchors(
        expected_trust, identity, loaded, (flags, verified_authority),
    )
    _validate_admitted_sealed_database(paths, database_fd, identity, loaded)
    return {
        "generation_id": expected_trust.video_generation_id,
        "revision_id": expected_trust.video_revision_id,
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
    }


def verify_admitted_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> dict[str, object]:
    return _verify_admitted_video_revision_snapshot(paths, expected_trust)


MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class VideoWindowOccurrence:
    occurrence_id: str
    source_revision_id: str
    authorization_ref: str
    temporal_binding_sha256: str


@dataclass(frozen=True)
class AdmittedVideoWindowRecord:
    vector_row_id: int
    expected_ordinal: int
    metadata: Mapping[str, object]
    occurrence_bindings: tuple[VideoWindowOccurrence, ...]
    processor_receipt: Mapping[str, object]


@dataclass(frozen=True)
class AdmittedVideoRevisionSnapshot:
    generation_id: str
    revision_id: str
    video_space_id: str
    runtime_identity: str
    space: Mapping[str, object]
    policy: Mapping[str, object]
    records: tuple[AdmittedVideoWindowRecord, ...]
    vectors: tuple[bytes, ...]
    declared_inventory: tuple[Mapping[str, object], ...] = ()
    expected_coverage: tuple[Mapping[str, object], ...] = ()
    generation: Mapping[str, object] = field(default_factory=dict)
    seal: Mapping[str, object] = field(default_factory=dict)
    artifact_commitments: Mapping[str, str] = field(default_factory=dict)
    authentication_sha256: str = ""
    _seal: object = field(default=None, repr=False, compare=False)


_ADMITTED_VIDEO_SNAPSHOT_SEAL = object()


def _authenticated_snapshot_digest(snapshot: AdmittedVideoRevisionSnapshot) -> str:
    projection = {
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "video_space_id": snapshot.video_space_id,
        "runtime_identity": snapshot.runtime_identity,
        "space": _detached_json_value(snapshot.space),
        "policy": _detached_json_value(snapshot.policy),
        "generation": _detached_json_value(snapshot.generation),
        "seal": _detached_json_value(snapshot.seal),
        "declared_inventory": _detached_json_value(snapshot.declared_inventory),
        "expected_coverage": _detached_json_value(snapshot.expected_coverage),
        "artifact_commitments": dict(snapshot.artifact_commitments),
        "records": [
            {
                "vector_row_id": row.vector_row_id,
                "expected_ordinal": row.expected_ordinal,
                "metadata": _detached_json_value(row.metadata),
                "occurrence_bindings": [vars(item) for item in row.occurrence_bindings],
                "processor_receipt": _detached_json_value(row.processor_receipt),
            }
            for row in snapshot.records
        ],
        "vectors": [hashlib.sha256(value).hexdigest() for value in snapshot.vectors],
    }
    return _domain_sha(_AUTHENTICATED_SNAPSHOT_DOMAIN, canonical_json_bytes(projection))


def _freeze_json_value(value: object) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_json_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json_value(item) for item in value)
    return value


def _stat_signature(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _file_signature(path: Path) -> tuple[int, int, int, int, int]:
    info = path.stat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return _stat_signature(info)


def _close_snapshot_descriptor(fd: int | None) -> None:
    if fd is not None:
        os.close(fd)


def _named_revision_artifact_paths(paths: VideoRevisionPaths) -> dict[str, Path]:
    return {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }


def _read_bounded_fd_chunks(fd: int, remaining_limit: int) -> bytes:
    chunks: list[bytes] = []
    remaining = remaining_limit + 1
    while remaining:
        chunk = os.read(fd, min(1024 * 1024, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_verified_snapshot_fd(
    fd: int,
    expected_signature: tuple[int, int, int, int, int],
    captured_bytes: int,
    path: Path,
) -> tuple[bytes, tuple[int, int, int, int, int]]:
    before = os.fstat(fd)
    before_signature = _stat_signature(before)
    if not stat.S_ISREG(before.st_mode) or before_signature != expected_signature:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    remaining_limit = MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES - captured_bytes
    if before.st_size > remaining_limit:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    raw = _read_bounded_fd_chunks(fd, remaining_limit)
    after_signature = _stat_signature(os.fstat(fd))
    unchanged = (
        len(raw) == before.st_size
        and before_signature == after_signature
        and _file_signature(path) == before_signature
    )
    if not unchanged:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    return raw, before_signature


def _open_and_capture_single_artifact(
    key: str,
    path: Path,
    expected_signature: tuple[int, int, int, int, int],
    captured_bytes: int,
) -> tuple[bytes, tuple[int, int, int, int, int], int | None]:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    keep_fd = key == "database"
    try:
        raw, before_signature = _read_verified_snapshot_fd(
            fd, expected_signature, captured_bytes, path,
        )
        return raw, before_signature, (fd if keep_fd else None)
    except BaseException:
        os.close(fd)
        raise
    finally:
        if not keep_fd:
            try:
                os.close(fd)
            except OSError:
                pass


def _validate_initial_snapshot_files(
    named_paths: Mapping[str, Path],
) -> dict[str, tuple[int, int, int, int, int]]:
    if any(not named_paths[key].is_file() for key in ("manifest", "database", "vectors")):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if any(not named_paths[key].is_file() for key in ("seal", "admission")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    initial = {key: _file_signature(path) for key, path in named_paths.items()}
    if sum(sig[2] for sig in initial.values()) > MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    return initial


def _capture_admitted_video_payloads(
    paths: VideoRevisionPaths,
) -> tuple[dict[str, bytes], dict[str, tuple[int, int, int, int, int]], int]:
    named_paths = _named_revision_artifact_paths(paths)
    initial = _validate_initial_snapshot_files(named_paths)
    payloads: dict[str, bytes] = {}
    signatures: dict[str, tuple[int, int, int, int, int]] = {}
    captured_bytes = 0
    database_fd: int | None = None
    try:
        for key, path in named_paths.items():
            raw, before_sig, kept_fd = _open_and_capture_single_artifact(
                key, path, initial[key], captured_bytes,
            )
            if kept_fd is not None:
                database_fd = kept_fd
            payloads[key] = raw
            signatures[key] = before_sig
            captured_bytes += len(raw)
        if captured_bytes > MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES:
            raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
        if database_fd is None:
            raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
        return payloads, signatures, database_fd
    except BaseException:
        _close_snapshot_descriptor(database_fd)
        raise


def _ensure_admitted_payloads_unchanged(
    paths: VideoRevisionPaths,
    signatures: Mapping[str, tuple[int, int, int, int, int]],
) -> None:
    named_paths = _named_revision_artifact_paths(paths)
    if any(_file_signature(named_paths[key]) != signature for key, signature in signatures.items()):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def read_provisional_real_eg2_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Isolated qualification-only reader for provisional REAL_EG2 snapshots."""
    is_provisional = bool(getattr(expected_trust, "provisional_qualification", False))
    is_real_eg2 = getattr(expected_trust, "expected_qualification_mode", "") == "REAL_EG2"
    if not is_provisional or not is_real_eg2:
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_REQUIRED")
    return _read_verified_video_revision_snapshot(paths, expected_trust, allow_provisional=True)


def read_admitted_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read a bounded immutable snapshot from exactly the authenticated sealed payloads."""
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC") not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    return _read_verified_video_revision_snapshot(paths, expected_trust, allow_provisional=False)


def read_pilot_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: PilotAdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read a model-free pilot snapshot without granting ordinary admission."""
    if type(expected_trust) is not PilotAdmissionTrustExpectation:
        raise ValueError("VIDEO_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False, allow_pilot=True,
    )


def read_actual_pilot_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: ActualPilotAdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read actual-pilot output only after current operational authority revalidation."""
    if type(expected_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False, allow_actual_pilot=True,
    )


def read_personal_local_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: object,
) -> AdmittedVideoRevisionSnapshot:
    """Read the pinned RC01 generation using local integrity anchors only."""
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    if type(expected_trust) is not PersonalLocalAdmissionTrustExpectation:
        raise ValueError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False,  # type: ignore[arg-type]
    )


def _verify_ordinary_v2_external_proofs_for_read(
    inputs: _OrdinaryV2ProofInputs,
) -> tuple[Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied,
        require_ordinary_v2_commitment_matches_proofs,
        verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    _require_ordinary_v2_proof_types(
        inputs, "ordinary V2 reader requires verifier-issued proof inputs",
    )
    commitment = inputs.commitment
    rights = verify_ordinary_v2_source_rights(
        inputs.source_rights.envelope_bytes,
        expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=inputs.source_rights_expected_scope,
        trust=inputs.source_rights_trust,
        now_utc=inputs.now_utc,
    )
    output = verify_ordinary_v2_output_attestation(
        inputs.output_evidence.envelope_bytes,
        expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=inputs.output_expected_scope,
        trust=inputs.output_trust,
        now_utc=inputs.now_utc,
    )
    if rights.test_only or output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot authorize ordinary V2 snapshot reading")
    require_ordinary_v2_commitment_matches_proofs(commitment, rights, output)
    return rights, output


def _verify_ordinary_v2_post_read_evidence(
    paths: VideoRevisionPaths,
    snapshot: AdmittedVideoRevisionSnapshot,
    commitment: Any,
    rights_and_output: tuple[Any, Any],
) -> None:
    from persistent_local_index.storage import WriterLock
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    rights, output = rights_and_output
    receipt_bytes = paths.admission_receipt.read_bytes()
    if hashlib.sha256(receipt_bytes).hexdigest() != snapshot.artifact_commitments.get("admission"):
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt changed after snapshot authentication")
    receipt = parse_canonical_json(receipt_bytes)
    mismatch = any(
        field_name != "admission_receipt_sha256" and receipt.get(field_name) != expected_val
        for field_name, expected_val in commitment.to_dict().items()
    )
    if mismatch:
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt differs from independent commitment")
    try:
        with WriterLock.existing_shared(paths.lock):
            _verify_persisted_ordinary_build_evidence(
                paths,
                output.payload.scope,
                receipt["artifact_inventory"],  # type: ignore[arg-type]
                paths.seal_receipt.read_bytes(),
                rights,
            )
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied(
            "ordinary V2 BUILD completion evidence changed after admission"
        ) from exc


def read_admitted_ordinary_v2_video_revision(
    paths: VideoRevisionPaths,
    *,
    commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    now_utc: object,
) -> tuple[AdmittedVideoRevisionSnapshot, "VerifiedOrdinaryV2AdmissionCapability"]:
    """Reverify independent proofs and return the authenticated V2 snapshot with its capability."""
    from vip_fvs.ordinary_v2_admission import issue_ordinary_v2_admission_capability

    inputs = _OrdinaryV2ProofInputs(
        commitment=commitment,
        source_rights=source_rights,
        output_evidence=output_evidence,
        source_rights_trust=source_rights_trust,
        output_trust=output_trust,
        source_rights_expected_scope=source_rights_expected_scope,
        output_expected_scope=output_expected_scope,
        now_utc=now_utc,
    )
    rights, output = _verify_ordinary_v2_external_proofs_for_read(inputs)
    _require_canonical_ordinary_v2_index_root(
        paths,
        inputs.commitment.index_root_id,
        "ordinary V2 commitment does not bind the canonical index root",
    )
    expected_trust = AdmissionTrustExpectation(
        inputs.commitment.generation_id,
        inputs.commitment.revision_id,
        inputs.commitment.admission_receipt_sha256,
        provisional_qualification=False,
        expected_qualification_mode="REAL_EG2",
    )
    snapshot = _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False, allow_ordinary_v2=True,
    )
    _verify_ordinary_v2_post_read_evidence(paths, snapshot, inputs.commitment, (rights, output))
    capability = issue_ordinary_v2_admission_capability(
        snapshot, commitment=commitment, source_rights=rights, output_evidence=output,
    )
    return snapshot, capability


def _load_snapshot_records_and_vectors(
    database_fd: int,
    identity: VideoIdentity,
    vector_bytes: bytes,
) -> tuple[tuple[AdmittedVideoWindowRecord, ...], tuple[bytes, ...]]:
    db = _open_video_database_snapshot(database_fd)
    try:
        expected_ordinals = {
            item["window_fingerprint"]: int(item["expected_ordinal"])  # type: ignore[arg-type]
            for item in identity.expected_coverage
        }
        records: list[AdmittedVideoWindowRecord] = []
        vectors: list[bytes] = []
        row_width = int(identity.space["dimension"]) * 4  # type: ignore[arg-type]
        for row in db.execute(
            "SELECT w.vector_row_id,w.window_fingerprint,w.metadata_json,r.canonical_json "
            "FROM video_windows w JOIN video_processor_receipts r USING(vector_row_id) "
            "ORDER BY w.vector_row_id"
        ):
            row_id = int(row["vector_row_id"])
            bindings = tuple(
                VideoWindowOccurrence(*binding)
                for binding in db.execute(
                    "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                    "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id",
                    (row_id,),
                )
            )
            records.append(AdmittedVideoWindowRecord(
                vector_row_id=row_id,
                expected_ordinal=expected_ordinals[row["window_fingerprint"]],
                metadata=_freeze_json_value(parse_canonical_json(bytes(row["metadata_json"]))),
                occurrence_bindings=bindings,
                processor_receipt=_freeze_json_value(parse_canonical_json(bytes(row["canonical_json"]))),
            ))
            offset = row_id * row_width
            vectors.append(vector_bytes[offset:offset + row_width])
        return tuple(records), tuple(vectors)
    finally:
        db.close()


def _build_authenticated_revision_snapshot(
    identity: VideoIdentity,
    payloads: Mapping[str, bytes],
    records_and_vectors: tuple[tuple[AdmittedVideoWindowRecord, ...], tuple[bytes, ...]],
) -> AdmittedVideoRevisionSnapshot:
    records, vectors = records_and_vectors
    commitments = MappingProxyType({
        key: hashlib.sha256(payloads[key]).hexdigest()
        for key in ("manifest", "database", "vectors", "seal", "admission")
    })
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id,
        runtime_identity=identity.runtime_identity,
        space=_freeze_json_value(dict(identity.space)),
        policy=_freeze_json_value(dict(identity.policy)),
        records=records,
        vectors=vectors,
        declared_inventory=tuple(_freeze_json_value(dict(item)) for item in identity.declared_inventory),
        expected_coverage=tuple(_freeze_json_value(dict(item)) for item in identity.expected_coverage),
        generation=_freeze_json_value(dict(identity.generation)),
        seal=_freeze_json_value(parse_canonical_json(payloads["seal"])),
        artifact_commitments=commitments,
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    return replace(snapshot, authentication_sha256=_authenticated_snapshot_digest(snapshot))


def _read_verified_video_revision_snapshot(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
    *,
    allow_provisional: bool,
    allow_pilot: bool = False,
    allow_actual_pilot: bool = False,
    allow_ordinary_v2: bool = False,
) -> AdmittedVideoRevisionSnapshot:
    from persistent_local_index.storage import WriterLock

    with WriterLock.existing_shared(paths.lock):
        payloads, signatures, database_fd = _capture_admitted_video_payloads(paths)
        try:
            _verify_admitted_video_revision_snapshot(
                paths,
                expected_trust,
                payloads,
                database_fd=database_fd,
                allow_provisional=allow_provisional,
                allow_pilot=allow_pilot,
                allow_actual_pilot=allow_actual_pilot,
                allow_ordinary_v2=allow_ordinary_v2,
            )
            identity = _identity_from_persisted(
                paths,
                expected_trust.video_generation_id,
                expected_trust.video_revision_id,
                manifest_payload=payloads["manifest"],
                database_payload=payloads["database"],
                database_fd=database_fd,
            )
            records_and_vectors = _load_snapshot_records_and_vectors(
                database_fd, identity, payloads["vectors"],
            )
            _ensure_admitted_payloads_unchanged(paths, signatures)
            return _build_authenticated_revision_snapshot(identity, payloads, records_and_vectors)
        finally:
            os.close(database_fd)

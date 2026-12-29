"""Deterministic video identity construction and specification validation helpers."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence

from ._video_persistence_constants import (
    _VIDEO_SPACE_DOMAIN,
    _VIDEO_POLICY_DOMAIN,
    _VIDEO_GENERATION_DOMAIN,
    _VIDEO_INVENTORY_DOMAIN,
    _VIDEO_EXPECTED_DOMAIN,
    _VIDEO_MANIFEST_DOMAIN,
    _D01_FINGERPRINT,
    _SPACE_FIELDS,
    _POLICY_FIELDS,
    _INVENTORY_FIELDS,
    _EXPECTED_FIELDS,
    _BINDING_FIELDS,
    _VALID_QUALIFICATION_MODES,
    _VALID_ADMISSION_SCHEMA_IDS,
    _is_nonempty_str,
    canonical_json_bytes,
    _domain_sha,
    _require_uuid4_string,
    _require_digest,
    _require_i64,
    _exact_object,
)
from ._video_persistence_types import (
    VideoBuildSpec,
    VideoIdentity,
    _video_identity_expected_coverage,
    _minimum_for_coordinate_field,
    temporal_binding_sha256,
)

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

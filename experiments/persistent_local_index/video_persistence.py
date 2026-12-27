"""Synthetic ordered-video persistence, isolated from historical image storage."""
from __future__ import annotations

import json
import math
import mmap
import re
import stat
import uuid
from collections.abc import Mapping, Sequence as ABCSequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType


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


def observed_pilot_artifact_identities(
    *, runtime_identity: str, space: Mapping[str, object], policy: Mapping[str, object],
    declared_inventory: Sequence[Mapping[str, object]], expected_coverage: Sequence[Mapping[str, object]],
    seal: Mapping[str, object], artifact_inventory: Mapping[str, str],
) -> dict[str, str]:
    """Compute observed persisted identities without aliasing R239 authorization digests."""
    observed_index_representation = hashlib.sha256(canonical_json_bytes({
        "runtime_identity": runtime_identity, "space": dict(space), "policy": dict(policy),
    })).hexdigest()
    observed_inventory_coverage = hashlib.sha256(canonical_json_bytes({
        "declared_inventory": [_detached_json_value(item) for item in declared_inventory],
        "expected_coverage": [_detached_json_value(item) for item in expected_coverage],
    })).hexdigest()
    execution_output = _domain_sha(b"VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1\x00", canonical_json_bytes({
        "observed_index_representation_sha256": observed_index_representation,
        "observed_inventory_coverage_sha256": observed_inventory_coverage,
        "generation_id": seal.get("generation_id"), "revision_id": seal.get("revision_id"),
        "immutable_manifest_sha256": seal.get("immutable_manifest_sha256"),
        "logical_records_sha256": seal.get("logical_records_sha256"),
        "artifact_inventory": dict(artifact_inventory),
    }))
    return {
        "observed_index_representation_sha256": observed_index_representation,
        "observed_inventory_coverage_sha256": observed_inventory_coverage,
        "execution_output_evidence_sha256": execution_output,
    }


def _validate_json_value(value: object) -> None:
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("NONFINITE_JSON_NUMBER")
        return
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("JSON_OBJECT_KEYS_MUST_BE_STRINGS")
        for item in value.values():
            _validate_json_value(item)
        return
    if type(value) in (list, tuple):
        for item in value:
            _validate_json_value(item)
        return
    raise ValueError("JSON_VALUE_TYPE_UNSUPPORTED")


def _detached_json_value(value: object) -> object:
    """Detach recursive containers only for video identity projection."""
    if isinstance(value, Mapping):
        return {key: _detached_json_value(item) for key, item in value.items()}
    if type(value) in (list, tuple):
        return [_detached_json_value(item) for item in value]
    return value


def parse_canonical_json(raw: bytes) -> dict[str, object]:
    """Parse one canonical JSON object, refusing duplicate keys and byte drift."""
    if type(raw) is not bytes:
        raise ValueError("CANONICAL_JSON_BYTES_REQUIRED")

    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("DUPLICATE_JSON_KEY")
            result[key] = value
        return result

    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE_JSON_NUMBER")),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("CANONICAL_JSON_PARSE_FAILED") from exc
    if type(value) is not dict or canonical_json_bytes(value) != raw:
        raise ValueError("CANONICAL_JSON_BYTES_MISMATCH")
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
    index_root: Path, video_generation_id: str, video_revision_id: str
) -> VideoRevisionPaths:
    if type(video_generation_id) is not str or re.fullmatch(r"[0-9a-f]{64}", video_generation_id) is None:
        raise ValueError("VIDEO_GENERATION_ID_INVALID")
    if type(video_revision_id) is not str:
        raise ValueError("VIDEO_REVISION_ID_INVALID")
    try:
        parsed_revision = uuid.UUID(video_revision_id)
    except (ValueError, AttributeError) as exc:
        raise ValueError("VIDEO_REVISION_ID_INVALID") from exc
    if parsed_revision.version != 4 or str(parsed_revision) != video_revision_id:
        raise ValueError("VIDEO_REVISION_ID_INVALID")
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


import hashlib
import os
import sqlite3
import tempfile
import numpy as np
import fcntl
from contextlib import contextmanager
from contextlib import contextmanager
from dataclasses import field
from typing import TYPE_CHECKING, Iterator, Sequence

if TYPE_CHECKING:
    from vip_fvs.ordinary_v2_admission import VerifiedOrdinaryV2AdmissionCapability


_VIDEO_SPACE_DOMAIN = b"VIP07:VIDEO-SPACE:v1\x00"
_VIDEO_POLICY_DOMAIN = b"VIP07:VIDEO-POLICY:v1\x00"
_VIDEO_GENERATION_DOMAIN = b"VIP07:VIDEO-GENERATION:v1\x00"
_VIDEO_INVENTORY_DOMAIN = b"VIP07:VIDEO-INVENTORY:v1\x00"
_VIDEO_EXPECTED_DOMAIN = b"VIP07:VIDEO-EXPECTED-COVERAGE:v1\x00"
_VIDEO_MANIFEST_DOMAIN = b"VIP07:VIDEO-MANIFEST:v1\x00"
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

        source_sha = "a" * 64
        frame_sha = "b" * 64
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
        occurrence = {
            "occurrence_id": "synthetic-occurrence-0",
            "source_revision_id": "synthetic-source-revision-0",
            "authorization_ref": "synthetic-authorization-0",
            "temporal_binding_sha256": "0" * 64,
        }
        binding = dict(occurrence)
        if _I64_MIN <= window_start_pts < _I64_MAX - 1:
            binding["temporal_binding_sha256"] = temporal_binding_sha256(
                window_fingerprint=fingerprint,
                occurrence_id=occurrence["occurrence_id"],
                source_revision_id=occurrence["source_revision_id"],
                source_sha256=source_sha,
                authorization_ref=occurrence["authorization_ref"],
                stream_index=0,
                start_pts=window_start_pts,
                end_pts_exclusive=window_start_pts + 2,
                timebase_num=1,
                timebase_den=30,
            )
        else:
            binding["temporal_binding_sha256"] = "0" * 64
        return cls(
            space={
                "schema_id": "vip07.video-space.v1",
                "model_identity": "synthetic-model-v1",
                "processor_identity": "synthetic-processor-v1",
                "representation_kind": "VIDEO_WINDOW",
                "encoder_contract_id": "synthetic-encoder-v1",
                "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
                "dimension": 2,
                "dtype": "<f4",
                "normalization_tolerance": 1e-6,
            },
            policy={
                "schema_id": "vip07.video-policy.v1",
                "window_construction_id": "synthetic-window-v1",
                "sampling_policy_id": "synthetic-sampling-v1",
                "sampling_policy_version": 1,
                "preprocessing_id": "synthetic-preprocess-v1",
                "stream_selection_policy_id": "synthetic-stream-v1",
                "source_time_policy_id": "source-pts-v1",
            },
            runtime_identity="synthetic-runtime-v1",
            declared_inventory=(
                {
                    "inventory_ordinal": 0,
                    "occurrence_id": occurrence["occurrence_id"],
                    "source_revision_id": occurrence["source_revision_id"],
                    "source_sha256": source_sha,
                    "authorization_ref": occurrence["authorization_ref"],
                },
            ),
            expected_coverage=(
                {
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
                },
            ),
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


def _domain_sha(domain: bytes, payload: bytes) -> str:
    return hashlib.sha256(domain + payload).hexdigest()


def _require_digest(value: object, label: str) -> str:
    if type(value) is not str or _SHA256_RE.fullmatch(value) is None:
        raise ValueError(f"{label}_INVALID")
    return value


def _ordinary_build_reservation_locators(root: Path, reservation_id: object) -> tuple[Path, Path]:
    """Validate the persisted identifier before deriving reservation paths."""
    checked_id = _require_digest(reservation_id, "ORDINARY_BUILD_RESERVATION_ID")
    return root / f"{checked_id}.json", root / f"{checked_id}.constructor-claim.json"


def _require_i64(value: object, label: str, *, minimum: int = _I64_MIN) -> int:
    if type(value) is not int or value < minimum or value > _I64_MAX:
        raise ValueError(f"{label}_OUT_OF_SQLITE_RANGE")
    return value


def _exact_object(value: Mapping[str, object], fields: Sequence[str], label: str) -> dict[str, object]:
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
    for item in value:
        if not isinstance(item, Mapping) or set(item) != set(_EXPECTED_FIELDS):
            projected.append(item)
            continue
        copied = {field_name: item[field_name] for field_name in _EXPECTED_FIELDS}
        copied["occurrence_bindings"] = _detached_json_value(copied["occurrence_bindings"])
        projected.append(copied)
    return tuple(projected)


def temporal_binding_sha256(**binding: object) -> str:
    fields = (
        "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256",
        "authorization_ref", "stream_index", "start_pts", "end_pts_exclusive",
        "timebase_num", "timebase_den",
    )
    obj = _exact_object(binding, fields, "TEMPORAL_BINDING")
    for name in ("window_fingerprint", "source_sha256"):
        _require_digest(obj[name], name.upper())
    for name in ("stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
        _require_i64(obj[name], name.upper(), minimum=0 if name == "stream_index" else (_I64_MIN if name in ("start_pts", "end_pts_exclusive") else 1))
    for name in ("occurrence_id", "source_revision_id", "authorization_ref"):
        if type(obj[name]) is not str or not obj[name]:
            raise ValueError(f"{name.upper()}_INVALID")
    return _domain_sha(b"VIP07:VIDEO-TEMPORAL-BINDING:v1\x00", canonical_json_bytes(obj))


def _canonical_array(value: Sequence[Mapping[str, object]], fields: Sequence[str], label: str) -> tuple[dict[str, object], ...]:
    if not isinstance(value, (tuple, list)) or not value:
        raise ValueError(f"{label}_MUST_BE_NONEMPTY")
    result = tuple(_exact_object(item, fields, label) for item in value)
    ord_field = "inventory_ordinal" if fields is _INVENTORY_FIELDS else "expected_ordinal"
    for ordinal, entry in enumerate(result):
        if _require_i64(entry[ord_field], ord_field.upper(), minimum=0) != ordinal:
            raise ValueError(f"{label}_ORDINALS_NOT_DENSE")
    return result


def _validated_inputs(spec: VideoBuildSpec) -> tuple[dict[str, object], dict[str, object], tuple[dict[str, object], ...], tuple[dict[str, object], ...], int]:
    if type(spec.qualification_mode) is not str or spec.qualification_mode not in {"SYNTHETIC", "REAL_EG2", "PERSONAL_LOCAL"}:
        raise ValueError("QUALIFICATION_MODE_INVALID")
    requested_schema_version = _require_i64(spec.video_storage_schema_version, "SCHEMA_VERSION", minimum=1)
    if requested_schema_version not in (1, 2):
        raise ValueError("VIDEO_SCHEMA_VERSION_UNSUPPORTED")
    if (spec.processor_receipt_schema_id != "vip07.video-processor-receipt.v1"
            or spec.seal_receipt_schema_id != "vip07.video-seal-receipt.v1"
            or spec.admission_receipt_schema_id not in {
                "vip07.video-admission-receipt.v1", "vip07.video-admission-receipt.v2",
            }):
        raise ValueError("VIDEO_RECEIPT_SCHEMA_UNSUPPORTED")
    if type(spec.runtime_identity) is not str or not spec.runtime_identity:
        raise ValueError("RUNTIME_IDENTITY_REQUIRED")
    space = _exact_object(spec.space, _SPACE_FIELDS, "VIDEO_SPACE")
    policy = _exact_object(spec.policy, _POLICY_FIELDS, "VIDEO_POLICY")
    if space["schema_id"] != "vip07.video-space.v1" or space["representation_kind"] != "VIDEO_WINDOW":
        raise ValueError("VIDEO_SPACE_SCHEMA_INVALID")
    if policy["schema_id"] != "vip07.video-policy.v1":
        raise ValueError("VIDEO_POLICY_SCHEMA_INVALID")
    for key, value in policy.items():
        if key == "sampling_policy_version":
            _require_i64(value, "POLICY_SAMPLING_VERSION", minimum=1)
        elif type(value) is not str or not value:
            raise ValueError(f"VIDEO_POLICY_{key.upper()}_INVALID")
    for key in ("model_identity", "processor_identity", "encoder_contract_id"):
        if type(space[key]) is not str or not space[key]:
            raise ValueError(f"{key.upper()}_REQUIRED")
    if space["d01_fingerprint"] != "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176":
        raise ValueError("D01_FINGERPRINT_MISMATCH")
    _require_i64(space["dimension"], "VECTOR_DIMENSION", minimum=1)
    if space["dtype"] != "<f4" or type(space["normalization_tolerance"]) is not float or space["normalization_tolerance"] != 1e-6:
        raise ValueError("VIDEO_VECTOR_CONTRACT_INVALID")
    inventory = _canonical_array(spec.declared_inventory, _INVENTORY_FIELDS, "DECLARED_INVENTORY")
    expected = _canonical_array(
        _video_identity_expected_coverage(spec.expected_coverage),
        _EXPECTED_FIELDS,
        "EXPECTED_COVERAGE",
    )
    by_occurrence: dict[str, dict[str, object]] = {}
    for entry in inventory:
        for key in ("occurrence_id", "source_revision_id", "authorization_ref"):
            if type(entry[key]) is not str or not entry[key]:
                raise ValueError(f"INVENTORY_{key.upper()}_INVALID")
        _require_digest(entry["source_sha256"], "INVENTORY_SOURCE_SHA256")
        if entry["occurrence_id"] in by_occurrence:
            raise ValueError("DECLARED_OCCURRENCE_DUPLICATE")
        by_occurrence[entry["occurrence_id"]] = entry
    seen_occurrences: set[str] = set()
    seen_fingerprints: set[str] = set()
    for window in expected:
        for key in ("window_fingerprint", "source_sha256"):
            _require_digest(window[key], f"EXPECTED_{key.upper()}")
        for key in ("stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den", "sampling_policy_version"):
            _require_i64(window[key], f"EXPECTED_{key.upper()}", minimum=0 if key == "stream_index" else (_I64_MIN if key in ("start_pts", "end_pts_exclusive") else 1))
        if window["end_pts_exclusive"] <= window["start_pts"]:
            raise ValueError("EXPECTED_WINDOW_INTERVAL_INVALID")
        for key in ("construction_id", "sampling_policy_id"):
            if type(window[key]) is not str or not window[key]:
                raise ValueError(f"EXPECTED_{key.upper()}_INVALID")
        if window["window_fingerprint"] in seen_fingerprints:
            raise ValueError("EXPECTED_WINDOW_FINGERPRINT_DUPLICATE")
        seen_fingerprints.add(window["window_fingerprint"])
        if (window["construction_id"] != policy["window_construction_id"]
                or window["sampling_policy_id"] != policy["sampling_policy_id"]
                or window["sampling_policy_version"] != policy["sampling_policy_version"]
                or type(window["sampling_policy_version"]) is not int):
            raise ValueError("EXPECTED_POLICY_VERSION_MISMATCH")
        bindings = window["occurrence_bindings"]
        if not isinstance(bindings, (list, tuple)) or not bindings:
            raise ValueError("EXPECTED_WINDOW_REQUIRES_OCCURRENCE")
        seen_in_window: set[str] = set()
        for raw_binding in bindings:
            binding = _exact_object(raw_binding, _BINDING_FIELDS, "EXPECTED_BINDING")
            occurrence_id = binding["occurrence_id"]
            inventory_entry = by_occurrence.get(occurrence_id) if type(occurrence_id) is str else None
            if inventory_entry is None or occurrence_id in seen_in_window:
                raise ValueError("EXPECTED_OCCURRENCE_UNKNOWN_OR_DUPLICATE")
            if (binding["source_revision_id"] != inventory_entry["source_revision_id"]
                    or binding["authorization_ref"] != inventory_entry["authorization_ref"]
                    or inventory_entry["source_sha256"] != window["source_sha256"]):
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
            seen_in_window.add(occurrence_id)
            seen_occurrences.add(occurrence_id)
        ordered_bindings = tuple(sorted((dict(b) for b in bindings), key=lambda b: b["occurrence_id"]))
        window["occurrence_bindings"] = ordered_bindings
    if seen_occurrences != set(by_occurrence):
        raise ValueError("DECLARED_OCCURRENCE_UNCOVERED")
    effective_schema_version = 2 if requested_schema_version == 2 or any(
        entry["start_pts"] < 0 or entry["end_pts_exclusive"] < 0 for entry in expected
    ) else 1
    return space, policy, inventory, expected, effective_schema_version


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
    revision_id = spec.revision_id or str(uuid.uuid4())
    try:
        parsed = uuid.UUID(revision_id)
    except (ValueError, AttributeError) as exc:
        raise ValueError("VIDEO_REVISION_ID_INVALID") from exc
    if type(revision_id) is not str or parsed.version != 4 or str(parsed) != revision_id:
        raise ValueError("VIDEO_REVISION_ID_INVALID")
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
        statement = statement.replace(
            "start_pts BETWEEN 0 AND 9223372036854775807",
            "start_pts BETWEEN -9223372036854775808 AND 9223372036854775807",
        ).replace(
            "end_pts_exclusive BETWEEN 1 AND 9223372036854775807",
            "end_pts_exclusive BETWEEN -9223372036854775808 AND 9223372036854775807",
        ).replace(
            "pts BETWEEN 0 AND 9223372036854775807",
            "pts BETWEEN -9223372036854775808 AND 9223372036854775807",
        )
        signed.append(statement)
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


def _connect_video_db(paths: VideoRevisionPaths) -> sqlite3.Connection:
    sealed = paths.seal_receipt.exists()
    target = f"file:{paths.database}?mode=ro&immutable=1" if sealed else str(paths.database)
    conn = sqlite3.connect(target, uri=sealed, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if sealed:
        journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    else:
        journal_mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        conn.execute("PRAGMA synchronous=FULL")
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        conn.close()
        raise ValueError("VIDEO_SQLITE_FOREIGN_KEYS_NOT_ENABLED")
    if str(journal_mode).lower() != "wal" or conn.execute("PRAGMA journal_mode").fetchone()[0].lower() != "wal":
        conn.close()
        raise ValueError("VIDEO_SQLITE_WAL_NOT_ENABLED")
    if not sealed and conn.execute("PRAGMA synchronous").fetchone()[0] != 2:
        conn.close()
        raise ValueError("VIDEO_SQLITE_SYNCHRONOUS_NOT_FULL")
    return conn


def _initialize_video_db(conn: sqlite3.Connection, identity: VideoIdentity, spec: VideoBuildSpec) -> None:
    with conn:
        for statement in _schema_sql_for_version(identity.generation["video_storage_schema_version"]):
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
        for entry in spec.declared_inventory:
            conn.execute(
                "INSERT INTO video_source_inventory VALUES (?,?,?,?,?)",
                tuple(entry[key] for key in _INVENTORY_FIELDS),
            )
        outcome_ordinal = 0
        for entry in spec.declared_inventory:
            conn.execute(
                "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
                (outcome_ordinal, "OCCURRENCE", entry["occurrence_id"]),
            )
            outcome_ordinal += 1
        for window in spec.expected_coverage:
            conn.execute(
                "INSERT INTO video_expected_windows VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                tuple(window[key] for key in _EXPECTED_FIELDS[:-1]),
            )
            for binding in window["occurrence_bindings"]:
                conn.execute(
                    "INSERT INTO video_expected_occurrences VALUES (?,?,?,?,?)",
                    (window["expected_ordinal"],) + tuple(binding[key] for key in _BINDING_FIELDS),
                )
            conn.execute(
                "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
                (outcome_ordinal, "WINDOW", window["window_fingerprint"]),
            )
            outcome_ordinal += 1


@contextmanager
def open_video_revision(
    paths: VideoRevisionPaths, identity: VideoIdentity, *, create: bool, _allow_finalization: bool = False
) -> Iterator[VideoStore]:
    from persistent_local_index.storage import WriterLock

    if paths.root != video_revision_paths(
        paths.root.parents[2], identity.video_generation_id, identity.video_revision_id
    ).root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    if paths.finalization_intent.exists() and not _allow_finalization:
        raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
    existed = paths.root.exists()
    if not existed and not create:
        raise ValueError("VIDEO_REVISION_MISSING")
    paths.root.parent.mkdir(parents=True, exist_ok=True)
    with WriterLock(paths.lock) as lock:
        if paths.finalization_intent.exists() and not _allow_finalization:
            raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
        if not paths.root.exists():
            paths.root.mkdir(parents=True)
            paths.staging.mkdir()
            _write_new_file(paths.vectors, b"")
            _write_new_file(paths.manifest, canonical_json_bytes(identity.manifest))
        else:
            if not paths.manifest.is_file() or not paths.database.is_file() or not paths.vectors.is_file():
                raise ValueError("VIDEO_REVISION_INCOMPLETE")
            if paths.manifest.read_bytes() != canonical_json_bytes(identity.manifest):
                raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
        conn = _connect_video_db(paths)
        try:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            if not tables:
                if not create:
                    raise ValueError("VIDEO_SCHEMA_MISSING")
                _initialize_video_db(conn, identity, _spec_from_identity(identity))
            else:
                expected_tables = {"video_generation_state", "video_source_inventory", "video_expected_windows", "video_expected_occurrences", "video_execution_outcomes", "video_windows", "video_window_frames", "video_window_occurrences", "video_processor_receipts"}
                if tables != expected_tables:
                    raise ValueError("VIDEO_SCHEMA_MISMATCH")
                row = conn.execute("SELECT video_generation_id, video_revision_id, immutable_manifest_sha256 FROM video_generation_state WHERE singleton=1").fetchone()
                if row is None or tuple(row) != (identity.video_generation_id, identity.video_revision_id, identity.immutable_manifest_sha256):
                    raise ValueError("VIDEO_DATABASE_IDENTITY_MISMATCH")
            store = VideoStore(paths, identity, conn, lock)
            try:
                yield store
            finally:
                store.close()
        except BaseException:
            conn.close()
            raise


def _spec_from_identity(identity: VideoIdentity) -> VideoBuildSpec:
    return VideoBuildSpec(
        space=identity.space,
        policy=identity.policy,
        runtime_identity=identity.runtime_identity,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        revision_id=identity.video_revision_id,
        qualification_mode=str(identity.generation["qualification_mode"]),
        video_storage_schema_version=identity.generation["video_storage_schema_version"],
    )


def _sync_parent(path: Path) -> None:
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_committed_mirror(paths: VideoRevisionPaths, identity: VideoIdentity,
                           rows: int, committed_bytes: int) -> None:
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
        "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state WHERE singleton=1"
    ).fetchone()
    if row is None:
        raise ValueError("VIDEO_GENERATION_STATE_MISSING")
    return _require_i64(row[0], "COMMITTED_WINDOW_COUNT", minimum=0), _require_i64(
        row[1], "COMMITTED_VECTOR_BYTES", minimum=0
    )


def _require_video_geometry(rows: int, size: int, width: int) -> None:
    from persistent_local_index.storage import require_committed_geometry

    require_committed_geometry(rows, size, width)


def _snapshot_receipt(window: object, receipt: object) -> tuple[dict[str, object], bytes, str]:
    from vip_fvs.eg2_runtime import (
        OrderedVideoWindow, ProcessorReceipt, _validate_window, ordered_video_window_fingerprint,
    )

    if type(window) is not OrderedVideoWindow or type(receipt) is not ProcessorReceipt:
        raise ValueError("VIDEO_WINDOW_AND_TYPED_RECEIPT_REQUIRED")
    fingerprint = _validate_window(window)
    if type(receipt.window_fingerprint) is not str or receipt.window_fingerprint != fingerprint:
        raise ValueError("PROCESSOR_RECEIPT_WINDOW_MISMATCH")
    if type(window.frames) is not tuple or not window.frames:
        raise ValueError("VIDEO_WINDOW_FRAMES_INVALID")
    frame_ids: list[str] = []
    frame_digests: list[str] = []
    frames: list[dict[str, object]] = []
    previous_pts = None
    for ordinal, frame in enumerate(window.frames):
        if type(frame.frame_id) is not str or not frame.frame_id:
            raise ValueError("VIDEO_FRAME_ID_INVALID")
        pts = _require_i64(frame.pts, "FRAME_PTS")
        if previous_pts is not None and pts <= previous_pts:
            raise ValueError("VIDEO_FRAME_PTS_NOT_STRICTLY_INCREASING")
        if not window.start_pts <= pts < window.end_pts_exclusive:
            raise ValueError("VIDEO_FRAME_PTS_OUTSIDE_WINDOW")
        digest = _require_digest(frame.decoded_input_sha256, "FRAME_DECODED_INPUT_SHA256")
        frame_ids.append(frame.frame_id)
        frame_digests.append(digest)
        frames.append({"ordinal": ordinal, "frame_id": frame.frame_id, "pts": pts, "decoded_input_sha256": digest})
        previous_pts = pts
    if (type(receipt.frame_ids) is not tuple
            or any(type(value) is not str for value in receipt.frame_ids)
            or receipt.frame_ids != tuple(frame_ids)):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_IDS_MISMATCH")
    if (type(receipt.decoded_input_sha256s) is not tuple
            or any(type(value) is not str or _SHA256_RE.fullmatch(value) is None
                   for value in receipt.decoded_input_sha256s)
            or receipt.decoded_input_sha256s != tuple(frame_digests)):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_DIGESTS_MISMATCH")
    if type(receipt.retained_frame_count) is not int or receipt.retained_frame_count != len(frames):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_COUNT_MISMATCH")
    if receipt.output_frame_ids is not None and (
        type(receipt.output_frame_ids) is not tuple or receipt.output_frame_ids != tuple(frame_ids)
    ):
        raise ValueError("PROCESSOR_RECEIPT_OUTPUT_IDS_INVALID")
    if type(receipt.evidence_scope) is not str or receipt.evidence_scope not in ("preflight", "forward_bound"):
        raise ValueError("PROCESSOR_RECEIPT_SCOPE_INVALID")
    processor_digest = receipt.processor_tensor_sha256
    model_digest = receipt.model_consumed_tensor_sha256
    if receipt.evidence_scope == "preflight":
        if processor_digest is not None or model_digest is not None:
            raise ValueError("PREFLIGHT_RECEIPT_DIGESTS_MUST_BE_NULL")
    else:
        _require_digest(processor_digest, "PROCESSOR_TENSOR_SHA256")
        _require_digest(model_digest, "MODEL_CONSUMED_TENSOR_SHA256")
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
    return {"frames": frames, "fingerprint": fingerprint}, raw, _domain_sha(
        b"VIP07:VIDEO-PROCESSOR-RECEIPT:v1\x00", raw
    )


def append_video_window(store: VideoStore, window: object, receipt: object,
                        occurrences: Sequence[Mapping[str, object]], vector: np.ndarray) -> int:
    conn = store.require_writer()
    _read_finalization_intent(store)
    window_record, receipt_bytes, receipt_sha = _snapshot_receipt(window, receipt)
    from vip_fvs.eg2_runtime import ordered_video_window_fingerprint

    fingerprint = window_record["fingerprint"]
    expected = next((entry for entry in store.identity.expected_coverage if entry["window_fingerprint"] == fingerprint), None)
    if expected is None:
        raise ValueError("VIDEO_WINDOW_NOT_EXPECTED")
    metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        "frames": window_record["frames"],
        **{key: getattr(window, key) for key in (
            "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num",
            "timebase_den", "construction_id", "sampling_policy_id", "sampling_policy_version",
        )},
    }
    metadata["window_fingerprint"] = fingerprint
    metadata["frames"] = window_record["frames"]
    if any(metadata[key] != expected[key] for key in (
        "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num",
        "timebase_den", "construction_id", "sampling_policy_id", "sampling_policy_version",
    )):
        raise ValueError("VIDEO_WINDOW_METADATA_MISMATCH")
    actual_bindings = tuple(_exact_object(value, _BINDING_FIELDS, "VIDEO_OCCURRENCE_BINDING") for value in occurrences)
    wanted_bindings = tuple(dict(binding) for binding in expected["occurrence_bindings"])
    if sorted(actual_bindings, key=lambda x: x["occurrence_id"]) != sorted(wanted_bindings, key=lambda x: x["occurrence_id"]):
        raise ValueError("VIDEO_WINDOW_OCCURRENCE_BINDINGS_MISMATCH")
    arr = np.asarray(vector)
    if arr.dtype.kind != "f" or arr.dtype.itemsize != 4:
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    private = np.array(arr, dtype="<f4", order="C", copy=True)
    if private.shape != (store.identity.space["dimension"],) or not np.isfinite(private).all():
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")
    norm = float(np.linalg.norm(private.astype(np.float64)))
    if norm == 0 or abs(norm - 1.0) > store.identity.space["normalization_tolerance"]:
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")
    vector_bytes = private.tobytes(order="C")
    vector_sha = _domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", vector_bytes)
    metadata_bytes = canonical_json_bytes(metadata)
    metadata_sha = _domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", metadata_bytes)
    committed_rows, committed_bytes = _video_committed_counts(conn)
    _require_video_geometry(committed_rows, committed_bytes, len(vector_bytes))
    physical = store.paths.vectors.stat().st_size
    if physical != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
    row_id = committed_rows
    _require_i64(row_id + 1, "COMMITTED_WINDOW_COUNT", minimum=0)
    _require_i64(committed_bytes + len(vector_bytes), "COMMITTED_VECTOR_BYTES", minimum=0)
    outcome = conn.execute(
        "SELECT outcome_ordinal FROM video_execution_outcomes WHERE subject_kind='WINDOW' AND subject_id=? AND status='PENDING'",
        (fingerprint,),
    ).fetchone()
    if outcome is None:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    if expected["expected_ordinal"] != row_id:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    with store.paths.vectors.open("ab") as handle:
        handle.write(vector_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    fault_hook = getattr(store, "fault_hook", None)
    if fault_hook is not None:
        fault_hook("vector_fsynced")
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT INTO video_windows VALUES (?,?,?,?,?,?)",
            (row_id, fingerprint, metadata_bytes, metadata_sha, vector_sha, receipt_sha),
        )
        for frame in window_record["frames"]:
            conn.execute("INSERT INTO video_window_frames VALUES (?,?,?,?,?)", (row_id, frame["ordinal"], frame["frame_id"], frame["pts"], frame["decoded_input_sha256"]))
        for binding in actual_bindings:
            conn.execute("INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)", (row_id,) + tuple(binding[key] for key in _BINDING_FIELDS))
        conn.execute(
            "INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)",
            (row_id, "vip07.video-processor-receipt.v1", receipt_sha, receipt_bytes, receipt.evidence_scope, receipt.retained_frame_count),
        )
        conn.execute("UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? WHERE outcome_ordinal=?", (row_id, outcome[0]))
        for binding in actual_bindings:
            pending = conn.execute(
                "SELECT 1 FROM video_expected_windows ew JOIN video_expected_occurrences eo USING(expected_ordinal) LEFT JOIN video_windows vw USING(window_fingerprint) WHERE eo.occurrence_id=? AND vw.vector_row_id IS NULL LIMIT 1",
                (binding["occurrence_id"],),
            ).fetchone()
            if pending is None:
                conn.execute(
                    "UPDATE video_execution_outcomes SET status='COMMITTED' WHERE subject_kind='OCCURRENCE' AND subject_id=?",
                    (binding["occurrence_id"],),
                )
        new_bytes = committed_bytes + len(vector_bytes)
        conn.execute("UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1", (row_id + 1, new_bytes))
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        conn.close()
        check = sqlite3.connect(f"file:{store.paths.database}?mode=ro", uri=True)
        try:
            state = check.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state WHERE singleton=1").fetchone()
            committed = check.execute("SELECT vector_sha256 FROM video_windows WHERE vector_row_id=? AND window_fingerprint=?", (row_id, fingerprint)).fetchone()
            if state != (row_id + 1, committed_bytes + len(vector_bytes)) or committed != (vector_sha,):
                raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")
        finally:
            check.close()
        conn = _connect_video_db(store.paths)
        store.connection = conn
    if fault_hook is not None:
        fault_hook("sqlite_committed")
    _write_committed_mirror(store.paths, store.identity, row_id + 1, committed_bytes + len(vector_bytes))
    return row_id


def recover_video_revision(store: VideoStore) -> tuple[int, int]:
    conn = store.require_writer()
    _read_finalization_intent(store)
    checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if checkpoint is None or checkpoint[0] != 0 or checkpoint[1] != checkpoint[2]:
        raise ValueError("VIDEO_SQLITE_RECOVERY_CHECKPOINT_FAILED")
    for suffix in ("-wal", "-journal"):
        sidecar = Path(str(store.paths.database) + suffix)
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT")
    rows, committed_bytes = _video_committed_counts(conn)
    row_width = store.identity.space["dimension"] * 4
    _require_video_geometry(rows, committed_bytes, row_width)
    physical = store.paths.vectors.stat().st_size
    if physical < committed_bytes:
        raise ValueError("VIDEO_VECTOR_SHORTER_THAN_COMMITTED")
    stale_mirror = _validate_committed_prefix(store, rows, committed_bytes, allow_stale_mirror=True)
    if physical == committed_bytes:
        if stale_mirror:
            _write_committed_mirror(store.paths, store.identity, rows, committed_bytes)
        return rows, committed_bytes
    tail = physical - committed_bytes
    if tail % row_width:
        raise ValueError("VIDEO_VECTOR_TAIL_NOT_ROW_ALIGNED")
    with store.paths.vectors.open("r+b") as handle:
        handle.truncate(committed_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    _sync_parent(store.paths.vectors)
    if stale_mirror:
        _write_committed_mirror(store.paths, store.identity, rows, committed_bytes)
    return rows, committed_bytes


def _validate_committed_prefix(store: VideoStore, rows: int, committed_bytes: int,
                               *, allow_stale_mirror: bool = False,
                               vector_payload: bytes | None = None,
                               vectors_fd: int | None = None) -> bool:
    conn = store.connection
    identity = store.identity
    if type(rows) is not int or rows < 0 or rows > len(identity.expected_coverage):
        raise ValueError("VIDEO_COMMITTED_ROW_COUNT_INVALID")
    state = conn.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
    if state is None or tuple(state[key] for key in ("video_generation_id", "video_revision_id", "video_space_id", "video_policy_id", "d01_fingerprint", "declared_inventory_sha256", "expected_coverage_sha256", "immutable_manifest_sha256", "vector_dimension", "vector_dtype", "normalization_tolerance", "qualification_mode")) != (
        identity.video_generation_id, identity.video_revision_id, identity.video_space_id, identity.video_policy_id,
        identity.space["d01_fingerprint"], identity.declared_inventory_sha256, identity.expected_coverage_sha256,
        identity.immutable_manifest_sha256, identity.space["dimension"], identity.space["dtype"],
        identity.space["normalization_tolerance"], identity.generation["qualification_mode"],
    ):
        raise ValueError("VIDEO_COMMITTED_STATE_IDENTITY_INVALID")
    actual_inventory = tuple(tuple(row) for row in conn.execute("SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref FROM video_source_inventory ORDER BY inventory_ordinal"))
    expected_inventory = tuple(tuple(item[field] for field in _INVENTORY_FIELDS) for item in identity.declared_inventory)
    if actual_inventory != expected_inventory:
        raise ValueError("VIDEO_COMMITTED_INVENTORY_MISMATCH")
    coverage_fields = tuple(field for field in _EXPECTED_FIELDS if field != "occurrence_bindings")
    actual_expected = tuple(tuple(row) for row in conn.execute("SELECT expected_ordinal,window_fingerprint,source_sha256,stream_index,start_pts,end_pts_exclusive,timebase_num,timebase_den,construction_id,sampling_policy_id,sampling_policy_version FROM video_expected_windows ORDER BY expected_ordinal"))
    expected_windows = tuple(tuple(item[field] for field in coverage_fields) for item in identity.expected_coverage)
    if actual_expected != expected_windows:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_WINDOWS_MISMATCH")
    actual_bindings = tuple(tuple(row) for row in conn.execute("SELECT ew.expected_ordinal,eo.occurrence_id,eo.source_revision_id,eo.authorization_ref,eo.temporal_binding_sha256 FROM video_expected_occurrences eo JOIN video_expected_windows ew USING(expected_ordinal) ORDER BY ew.expected_ordinal,eo.occurrence_id"))
    expected_bindings = tuple((item["expected_ordinal"], binding["occurrence_id"], binding["source_revision_id"], binding["authorization_ref"], binding["temporal_binding_sha256"]) for item in identity.expected_coverage for binding in sorted(item["occurrence_bindings"], key=lambda value: value["occurrence_id"]))
    if actual_bindings != expected_bindings:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_BINDINGS_MISMATCH")
    if tuple(row[0] for row in conn.execute("SELECT vector_row_id FROM video_windows ORDER BY vector_row_id")) != tuple(range(rows)):
        raise ValueError("VIDEO_COMMITTED_ROW_IDS_INVALID")
    for table in ("video_window_frames", "video_window_occurrences", "video_processor_receipts"):
        if conn.execute(f"SELECT 1 FROM {table} evidence LEFT JOIN video_windows w USING(vector_row_id) WHERE w.vector_row_id IS NULL LIMIT 1").fetchone():
            raise ValueError("VIDEO_COMMITTED_ORPHAN_EVIDENCE")
    if tuple(row[0] for row in conn.execute("SELECT vector_row_id FROM video_processor_receipts ORDER BY vector_row_id")) != tuple(range(rows)):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_ROW_SET_INVALID")
    windows = conn.execute("SELECT * FROM video_windows ORDER BY vector_row_id").fetchall()
    if len(windows) != rows:
        raise ValueError("VIDEO_COMMITTED_WINDOW_COUNT_MISMATCH")

    frames_by_row: dict[int, list[sqlite3.Row]] = {}
    for frame in conn.execute(
        "SELECT vector_row_id,ordinal,frame_id,pts,decoded_input_sha256 "
        "FROM video_window_frames ORDER BY vector_row_id,ordinal"
    ):
        frames_by_row.setdefault(frame["vector_row_id"], []).append(frame)
    receipts_by_row: dict[int, sqlite3.Row] = {
        receipt["vector_row_id"]: receipt
        for receipt in conn.execute("SELECT * FROM video_processor_receipts ORDER BY vector_row_id")
    }
    bindings_by_row: dict[int, list[tuple[object, ...]]] = {}
    for binding in conn.execute(
        "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
    ):
        bindings_by_row.setdefault(binding["vector_row_id"], []).append((
            binding["occurrence_id"],
            binding["source_revision_id"],
            binding["authorization_ref"],
            binding["temporal_binding_sha256"],
        ))

    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint

    dimension = identity.space["dimension"]
    row_bytes = dimension * 4
    expected_vector_bytes = rows * row_bytes
    tolerance = identity.space["normalization_tolerance"]
    owned_vector_fd: int | None = None
    vector_mmap: mmap.mmap | None = None
    vector_view: memoryview | None = None
    vector_matrix: np.ndarray | None = None
    chunk_matrix: np.ndarray | None = None
    try:
        if rows > 0:
            if vector_payload is not None:
                if len(vector_payload) < expected_vector_bytes:
                    raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
                vector_view = memoryview(vector_payload)[:expected_vector_bytes]
            else:
                if vectors_fd is not None:
                    fd = vectors_fd
                else:
                    nofollow = getattr(os, "O_NOFOLLOW", 0)
                    owned_vector_fd = os.open(store.paths.vectors, os.O_RDONLY | nofollow)
                    fd = owned_vector_fd
                file_size = os.fstat(fd).st_size
                if file_size < expected_vector_bytes:
                    raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
                vector_mmap = mmap.mmap(fd, 0, access=mmap.ACCESS_READ)
                vector_view = memoryview(vector_mmap)[:expected_vector_bytes]
            vector_matrix = np.frombuffer(vector_view, dtype="<f4", count=rows * dimension).reshape(rows, dimension)
            for chunk_start in range(0, rows, _VECTOR_NORM_CHUNK_ROWS):
                chunk_end = min(chunk_start + _VECTOR_NORM_CHUNK_ROWS, rows)
                for row in windows[chunk_start:chunk_end]:
                    row_id = row["vector_row_id"]
                    offset = row_id * row_bytes
                    with vector_view[offset:offset + row_bytes] as row_slice:
                        if len(row_slice) != row_bytes or _domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", row_slice) != row["vector_sha256"]:
                            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
                chunk_matrix = vector_matrix[chunk_start:chunk_end]
                if not np.isfinite(chunk_matrix).all():
                    raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
                norms = np.linalg.norm(chunk_matrix.astype(np.float64), axis=1)
                if not np.isfinite(norms).all() or np.any(np.abs(norms - 1.0) > tolerance):
                    raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
                chunk_matrix = None
            vector_matrix = None
            vector_view.release()
            vector_view = None
            if vector_mmap is not None:
                vector_mmap.close()
                vector_mmap = None

        for row in windows:
            row_id = row["vector_row_id"]
            metadata = bytes(row["metadata_json"])
            if _domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", metadata) != row["metadata_sha256"]:
                raise ValueError("VIDEO_COMMITTED_METADATA_CORRUPT")
            parsed_metadata = parse_canonical_json(metadata)
            expected = identity.expected_coverage[row_id]
            frames = frames_by_row.get(row_id, [])
            expected_metadata = {"schema_id": "vip07.video-window-metadata.v1", **{key: expected[key] for key in expected if key not in ("expected_ordinal", "occurrence_bindings")}, "window_fingerprint": expected["window_fingerprint"], "frames": [{"ordinal": frame["ordinal"], "frame_id": frame["frame_id"], "pts": frame["pts"], "decoded_input_sha256": frame["decoded_input_sha256"]} for frame in frames]}
            if canonical_json_bytes(parsed_metadata) != canonical_json_bytes(expected_metadata):
                raise ValueError("VIDEO_COMMITTED_METADATA_FIELDS_INVALID")
            receipt = receipts_by_row.get(row_id)
            if receipt is None:
                raise ValueError("VIDEO_COMMITTED_RECEIPT_MISSING")
            receipt_json = parse_canonical_json(bytes(receipt["canonical_json"]))
            if not frames or tuple(frame["ordinal"] for frame in frames) != tuple(range(len(frames))) or any(frames[i]["pts"] >= frames[i + 1]["pts"] for i in range(len(frames) - 1)):
                raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")
            receipt_fields = {
                "schema_id", "window_fingerprint", "frame_ids", "decoded_input_sha256s",
                "retained_frame_count", "output_frame_ids", "evidence_scope",
                "processor_tensor_sha256", "model_consumed_tensor_sha256",
            }
            if (set(receipt_json) != receipt_fields
                    or type(receipt["schema_id"]) is not str
                    or type(receipt["retained_frame_count"]) is not int
                    or type(receipt_json.get("schema_id")) is not str
                    or type(receipt_json.get("window_fingerprint")) is not str
                    or type(receipt_json.get("frame_ids")) is not list
                    or any(type(value) is not str for value in receipt_json["frame_ids"])
                    or type(receipt_json.get("decoded_input_sha256s")) is not list
                    or any(type(value) is not str for value in receipt_json["decoded_input_sha256s"])
                    or type(receipt_json.get("retained_frame_count")) is not int
                    or (receipt_json.get("output_frame_ids") is not None and (
                        type(receipt_json["output_frame_ids"]) is not list
                        or any(type(value) is not str for value in receipt_json["output_frame_ids"])
                    ))
                    or type(receipt["evidence_scope"]) is not str
                    or type(receipt_json.get("evidence_scope")) is not str):
                raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
            if (receipt["schema_id"] != "vip07.video-processor-receipt.v1" or receipt["retained_frame_count"] != len(frames)
                    or receipt_json.get("window_fingerprint") != row["window_fingerprint"]
                    or receipt_json.get("frame_ids") != [frame["frame_id"] for frame in frames]
                    or receipt_json.get("decoded_input_sha256s") != [frame["decoded_input_sha256"] for frame in frames]
                    or receipt_json.get("retained_frame_count") != len(frames)
                    or receipt["evidence_scope"] != receipt_json.get("evidence_scope")):
                raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
            if receipt_json.get("output_frame_ids") not in (None, [frame["frame_id"] for frame in frames]):
                raise ValueError("VIDEO_COMMITTED_RECEIPT_OUTPUT_IDS_INVALID")
            if receipt_json.get("evidence_scope") == "preflight":
                if receipt_json.get("processor_tensor_sha256") is not None or receipt_json.get("model_consumed_tensor_sha256") is not None:
                    raise ValueError("VIDEO_COMMITTED_PREFLIGHT_DIGESTS_INVALID")
            elif receipt_json.get("evidence_scope") == "forward_bound":
                _require_digest(receipt_json.get("processor_tensor_sha256"), "PROCESSOR_TENSOR_SHA256")
                _require_digest(receipt_json.get("model_consumed_tensor_sha256"), "MODEL_CONSUMED_TENSOR_SHA256")
            else:
                raise ValueError("VIDEO_COMMITTED_RECEIPT_SCOPE_INVALID")
            expected_metadata_fields = expected
            if any(type(frame["pts"]) is not int or not expected_metadata_fields["start_pts"] <= frame["pts"] < expected_metadata_fields["end_pts_exclusive"] or type(frame["decoded_input_sha256"]) is not str or _SHA256_RE.fullmatch(frame["decoded_input_sha256"]) is None for frame in frames):
                raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")
            persisted_window = OrderedVideoWindow(
                source_sha256=parsed_metadata["source_sha256"],
                stream_index=parsed_metadata["stream_index"], start_pts=parsed_metadata["start_pts"],
                end_pts_exclusive=parsed_metadata["end_pts_exclusive"],
                timebase_num=parsed_metadata["timebase_num"], timebase_den=parsed_metadata["timebase_den"],
                construction_id=parsed_metadata["construction_id"],
                sampling_policy_id=parsed_metadata["sampling_policy_id"],
                sampling_policy_version=parsed_metadata["sampling_policy_version"],
                frames=tuple(OrderedVideoFrame(frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], None)
                             for frame in frames),
            )
            if ordered_video_window_fingerprint(persisted_window) != row["window_fingerprint"]:
                raise ValueError("VIDEO_COMMITTED_D01_FINGERPRINT_MISMATCH")
            expected_row_bindings = tuple(sorted((binding["occurrence_id"], binding["source_revision_id"], binding["authorization_ref"], binding["temporal_binding_sha256"]) for binding in expected["occurrence_bindings"]))
            actual_row_bindings = tuple(bindings_by_row.get(row_id, ()))
            if actual_row_bindings != expected_row_bindings:
                raise ValueError("VIDEO_COMMITTED_ROW_BINDINGS_INVALID")
            if _domain_sha(b"VIP07:VIDEO-PROCESSOR-RECEIPT:v1\x00", bytes(receipt["canonical_json"])) != receipt["receipt_sha256"] or receipt["receipt_sha256"] != row["processor_receipt_sha256"]:
                raise ValueError("VIDEO_COMMITTED_RECEIPT_CORRUPT")
    finally:
        chunk_matrix = None
        vector_matrix = None
        if vector_view is not None:
            vector_view.release()
        if vector_mmap is not None:
            vector_mmap.close()
        if owned_vector_fd is not None:
            os.close(owned_vector_fd)
    expected_outcomes = {}
    for item in identity.declared_inventory:
        required = [index for index, coverage in enumerate(identity.expected_coverage) if any(binding["occurrence_id"] == item["occurrence_id"] for binding in coverage["occurrence_bindings"])]
        expected_outcomes[("OCCURRENCE", item["occurrence_id"])] = ("COMMITTED" if all(index < rows for index in required) else "PENDING", None)
    expected_outcomes.update({("WINDOW", item["window_fingerprint"]): ("COMMITTED" if index < rows else "PENDING", index if index < rows else None) for index, item in enumerate(identity.expected_coverage)})
    outcomes = tuple(conn.execute("SELECT outcome_ordinal,subject_kind,subject_id,status,vector_row_id,reason_code FROM video_execution_outcomes ORDER BY outcome_ordinal"))
    outcome_keys = tuple((outcome["subject_kind"], outcome["subject_id"]) for outcome in outcomes)
    if (tuple(outcome["outcome_ordinal"] for outcome in outcomes) != tuple(range(len(expected_outcomes)))
            or len(outcome_keys) != len(set(outcome_keys)) or set(outcome_keys) != set(expected_outcomes)
            or any((outcome["status"], outcome["vector_row_id"]) != expected_outcomes[(outcome["subject_kind"], outcome["subject_id"])] or outcome["reason_code"] is not None for outcome in outcomes)):
        raise ValueError("VIDEO_COMMITTED_OUTCOMES_INVALID")
    stale_mirror = False
    if store.paths.committed_mirror.exists():
        mirror = parse_canonical_json(store.paths.committed_mirror.read_bytes())
        if (set(mirror) != {"video_generation_id", "video_revision_id", "committed_window_count", "committed_vector_bytes"}
                or mirror.get("video_generation_id") != identity.video_generation_id
                or mirror.get("video_revision_id") != identity.video_revision_id
                or type(mirror.get("committed_window_count")) is not int
                or type(mirror.get("committed_vector_bytes")) is not int):
            raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
        mirror_rows, mirror_bytes = mirror["committed_window_count"], mirror["committed_vector_bytes"]
        if (mirror_rows, mirror_bytes) == (rows, committed_bytes):
            return False
        if (mirror_rows < 0 or mirror_rows >= rows or mirror_bytes < 0
                or mirror_bytes != mirror_rows * identity.space["dimension"] * 4):
            raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
        stale_mirror = True
        if not allow_stale_mirror:
            raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    return stale_mirror


def _read_finalization_intent(store: VideoStore) -> dict[str, object] | None:
    if not store.paths.finalization_intent.exists():
        return None
    expected = {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": store.identity.video_generation_id,
        "video_revision_id": store.identity.video_revision_id,
        "immutable_manifest_sha256": store.identity.immutable_manifest_sha256,
    }
    try:
        actual = parse_canonical_json(store.paths.finalization_intent.read_bytes())
    except ValueError as exc:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID") from exc
    if actual != expected:
        raise ValueError("VIDEO_FINALIZATION_INTENT_MISMATCH")
    raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")


def _validate_complete_revision(store: VideoStore, rows: int, committed_bytes: int,
                                *, vector_payload: bytes | None = None,
                                vectors_fd: int | None = None) -> None:
    if rows > len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_WINDOW_SET_MISMATCH")
    _validate_committed_prefix(
        store, rows, committed_bytes,
        vector_payload=vector_payload, vectors_fd=vectors_fd,
    )
    if rows != len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_INCOMPLETE")


def begin_video_finalization(store: VideoStore) -> dict[str, object]:
    conn = store.require_writer()
    try:
        _read_finalization_intent(store)
    except ValueError as exc:
        if str(exc) == "VIDEO_FINALIZATION_ALREADY_STARTED":
            rows, committed_bytes = _video_committed_counts(conn)
            _validate_complete_revision(store, rows, committed_bytes)
            return {
                "schema_id": "vip07.video-finalization-intent.v1",
                "video_generation_id": store.identity.video_generation_id,
                "video_revision_id": store.identity.video_revision_id,
                "immutable_manifest_sha256": store.identity.immutable_manifest_sha256,
            }
        raise
    rows, committed_bytes = _video_committed_counts(conn)
    _validate_complete_revision(store, rows, committed_bytes)
    record = {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": store.identity.video_generation_id,
        "video_revision_id": store.identity.video_revision_id,
        "immutable_manifest_sha256": store.identity.immutable_manifest_sha256,
    }
    payload = canonical_json_bytes(record)
    _write_new_file(store.paths.finalization_intent, payload)
    _sync_parent(store.paths.finalization_intent)
    return record


def _logical_records_sha256(conn: sqlite3.Connection) -> str:
    projections = {
        "declared_inventory": ("SELECT * FROM video_source_inventory ORDER BY inventory_ordinal",),
        "execution_outcomes": ("SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal",),
        "windows": ("SELECT * FROM video_windows ORDER BY vector_row_id",),
        "window_frames": ("SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal",),
        "occurrence_bindings": ("SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id",),
        "processor_receipts": ("SELECT * FROM video_processor_receipts ORDER BY vector_row_id",),
    }
    records: dict[str, list[dict[str, object]]] = {}
    for name, (query,) in projections.items():
        values = []
        for row in conn.execute(query):
            item = dict(row)
            for key, value in tuple(item.items()):
                if isinstance(value, bytes) and key in ("metadata_json", "canonical_json"):
                    item[key] = parse_canonical_json(value)
            values.append(item)
        records[name] = values
    bindings_by_ordinal: dict[int, list[dict[str, object]]] = {}
    for binding in conn.execute(
        "SELECT expected_ordinal,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_expected_occurrences ORDER BY expected_ordinal,occurrence_id"
    ):
        bindings_by_ordinal.setdefault(binding["expected_ordinal"], []).append({
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "authorization_ref": binding["authorization_ref"],
            "temporal_binding_sha256": binding["temporal_binding_sha256"],
        })
    expected_coverage = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = bindings_by_ordinal.get(row["expected_ordinal"], [])
        expected_coverage.append(item)
    records["expected_coverage"] = expected_coverage
    return _domain_sha(b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00", canonical_json_bytes(records))


def _validate_seal_payload(paths: VideoRevisionPaths, identity: VideoIdentity,
                           seal: Mapping[str, object], *, require_receipt_file: bool = True,
                           manifest_payload: bytes | None = None,
                           seal_payload: bytes | None = None,
                           database_payload: bytes | None = None,
                           vector_payload: bytes | None = None,
                           database_sha256: str | None = None,
                           vector_sha256: str | None = None,
                           vector_size: int | None = None,
                           database_fd: int | None = None,
                           vectors_fd: int | None = None) -> None:
    seal_fields = {
        "schema_id", "generation_id", "revision_id", "space_id", "policy_id", "d01_fingerprint",
        "declared_inventory_sha256", "expected_coverage_sha256", "immutable_manifest_sha256",
        "logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256", "vector_dimension",
        "vector_dtype", "normalization_tolerance", "committed_window_count", "committed_vector_bytes",
        "coverage_state", "qualification_mode",
    }
    if set(seal) != seal_fields:
        raise ValueError("VIDEO_SEAL_RECEIPT_FIELDS_INVALID")
    if (type(seal.get("schema_id")) is not str or seal["schema_id"] != "vip07.video-seal-receipt.v1"
            or type(seal.get("qualification_mode")) is not str
            or seal["qualification_mode"] != identity.generation["qualification_mode"]
            or type(seal.get("coverage_state")) is not str or seal["coverage_state"] != "COMPLETE"):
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
    if any(type(seal.get(key)) is not type(value) or seal[key] != value for key, value in fixed.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    for key in ("logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256"):
        _require_digest(seal.get(key), f"SEAL_{key.upper()}")
    persisted_manifest = paths.manifest.read_bytes() if manifest_payload is None else manifest_payload
    if (not paths.manifest.is_file() or persisted_manifest != canonical_json_bytes(identity.manifest)
            or _domain_sha(b"VIP07:VIDEO-MANIFEST:v1\x00", persisted_manifest) != identity.immutable_manifest_sha256):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    intent = {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
    }
    if not paths.finalization_intent.is_file() or parse_canonical_json(paths.finalization_intent.read_bytes()) != intent:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID")
    if require_receipt_file and (
        not paths.seal_receipt.is_file()
        or (paths.seal_receipt.read_bytes() if seal_payload is None else seal_payload)
        != canonical_json_bytes(dict(seal))
    ):
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
    if database_sha256 is not None:
        actual_database_sha256 = database_sha256
    elif database_payload is not None:
        actual_database_sha256 = hashlib.sha256(database_payload).hexdigest()
    else:
        actual_database_sha256, _ = _stream_sha256_path(paths.database)
    if vector_sha256 is not None:
        actual_vector_sha256 = vector_sha256
        actual_vector_size = vector_size if vector_size is not None else (
            os.fstat(vectors_fd).st_size if vectors_fd is not None else paths.vectors.stat().st_size
        )
    elif vector_payload is not None:
        actual_vector_sha256 = hashlib.sha256(vector_payload).hexdigest()
        actual_vector_size = len(vector_payload)
    else:
        actual_vector_sha256, actual_vector_size = _stream_sha256_path(paths.vectors)
    if (actual_database_sha256 != seal["sqlite_file_sha256"]
            or actual_vector_sha256 != seal["vector_file_sha256"]):
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(paths.database) + suffix).exists():
            raise ValueError("VIDEO_SQLITE_SIDECAR_REMAINS")
    if database_payload is not None and database_fd is None:
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    db = (_open_video_database_snapshot(database_fd) if database_fd is not None else
          sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True))
    db.row_factory = sqlite3.Row
    try:
        rows, committed_bytes = _video_committed_counts(db)
        _require_video_geometry(rows, committed_bytes, identity.space["dimension"] * 4)
        store = VideoStore(paths, identity, db, object())
        _validate_complete_revision(
            store, rows, committed_bytes,
            vector_payload=vector_payload, vectors_fd=vectors_fd,
        )
        if (type(seal.get("committed_window_count")) is not int
                or type(seal.get("committed_vector_bytes")) is not int
                or (seal["committed_window_count"], seal["committed_vector_bytes"]) != (rows, committed_bytes)
                or actual_vector_size != committed_bytes
                or committed_bytes != rows * identity.space["dimension"] * 4):
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        if _logical_records_sha256(db) != seal["logical_records_sha256"]:
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()


def resume_video_finalization(paths: VideoRevisionPaths, identity: VideoIdentity) -> dict[str, object]:
    if paths.seal_receipt.is_file():
        from persistent_local_index.storage import WriterLock
        with WriterLock(paths.lock):
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
        return receipt
    with open_video_revision(paths, identity, create=False, _allow_finalization=True) as store:
        try:
            marker = _read_finalization_intent(store)
        except ValueError as exc:
            if str(exc) != "VIDEO_FINALIZATION_ALREADY_STARTED":
                raise
            marker = {"present": True}
        if marker is None:
            raise ValueError("VIDEO_FINALIZATION_INTENT_MISSING")
        if paths.seal_receipt.exists():
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
            return receipt
        conn = store.require_writer()
        rows, committed_bytes = _video_committed_counts(conn)
        row_width = identity.space["dimension"] * 4
        _require_video_geometry(rows, committed_bytes, row_width)
        _validate_complete_revision(store, rows, committed_bytes)
        if store.paths.vectors.stat().st_size != committed_bytes:
            raise ValueError("VIDEO_VECTOR_LENGTH_MISMATCH_AT_SEAL")
        checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        if checkpoint is None or checkpoint[0] != 0 or checkpoint[1] != checkpoint[2]:
            raise ValueError("VIDEO_SQLITE_CHECKPOINT_FAILED")
        store.close()
        sidecars = [Path(str(paths.database) + suffix) for suffix in ("-wal", "-shm", "-journal")]
        if any(path.exists() and path.stat().st_size for path in sidecars):
            raise ValueError("VIDEO_SQLITE_SIDECAR_REMAINS")
        for target in (paths.database, paths.vectors):
            fd = os.open(target, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        _sync_parent(paths.database)
        # Re-open immutable payload read-only for the final logical projection.
        ro = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
        ro.row_factory = sqlite3.Row
        try:
            logical_sha = _logical_records_sha256(ro)
        finally:
            ro.close()
        receipt = {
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
    return _domain_sha(
        b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(dict(receipt))
    )


def _pilot_admission_receipt_sha256(receipt: Mapping[str, object]) -> str:
    return _domain_sha(
        b"VIP07:PILOT-VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(dict(receipt))
    )


def _actual_pilot_admission_receipt_sha256(receipt: Mapping[str, object]) -> str:
    return _domain_sha(
        b"VIP07:ACTUAL-PILOT-VIDEO-ADMISSION-RECEIPT:v1\x00", canonical_json_bytes(dict(receipt))
    )


_ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "operational_authorization",
    "runtime_representation_identity_sha256", "source_window_authorization_sha256",
    "output_evidence_sha256", "observed_index_representation_sha256",
    "observed_inventory_coverage_sha256", "execution_output_evidence_sha256",
    "artifact_inventory", "seal_receipt_sha256", "immutable_manifest_sha256",
    "logical_records_sha256", "coverage_state", "decision",
})
_ORDINARY_V2_ADMISSION_RECEIPT_FIELDS = frozenset({
    "schema_id", "generation_id", "revision_id", "owner_manifest_sha256", "source_id", "source_revision",
    "source_rights_grant_sha256", "source_rights_issuer_ref", "source_rights_issuer_fingerprint",
    "source_rights_trust_config_sha256", "source_rights_trust_status_sha256", "output_attestation_sha256",
    "output_issuer_ref", "output_issuer_fingerprint", "output_trust_config_sha256",
    "output_trust_status_sha256", "representation_version", "effective_modality_config_sha256",
    "profile_fingerprint", "model_revision", "model_inventory_sha256", "weights_sha256",
    "processor_digest", "runtime_lock_sha256", "package_set_sha256", "index_root_id",
    "vector_inventory_sha256", "output_inventory_sha256", "artifact_inventory", "seal_receipt_sha256",
    "immutable_manifest_sha256", "logical_records_sha256", "coverage_state", "decision",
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
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
            raise ValueError("ORDINARY_BUILD_EVIDENCE_CHANGED_DURING_READ")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _verify_persisted_ordinary_build_evidence(
    paths: VideoRevisionPaths, output_scope: object, artifact_inventory: Mapping[str, str], seal_bytes: bytes,
    source_rights: object,
) -> None:
    """Reconcile versioned signed evidence to its exact persisted BUILD chain."""
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from vip_fvs.ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from vip_fvs.ordinary_v2_build_authority import _checked_reservation_root, _RESERVATION_ROOT
    from vip_fvs.source_authority.contracts import OrdinaryV2OutputAttestationScopeV2

    evidence_path = paths.root / "ordinary-build-evidence.json"
    if type(output_scope) is not OrdinaryV2OutputAttestationScopeV2:
        raise ValueError("ORDINARY_BUILD_OUTPUT_REQUIRES_VERSIONED_ATTESTATION")
    if (type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL
            or source_rights.test_only):
        raise ValueError("ORDINARY_BUILD_SOURCE_RIGHTS_PROOF_INVALID")
    raw = _read_build_evidence_file(evidence_path)
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(parse_canonical_json(raw))
    record = dict(evidence.to_mapping())
    expected_inventory_sha = hashlib.sha256(canonical_json_bytes(dict(artifact_inventory))).hexdigest()
    if (evidence.sha256 != output_scope.build_evidence_sha256
            or record["classification"] != "OPERATIONAL"
            or record["terminal_disposition"] != "SUCCEEDED"
            or record["constructor_count"] != 1
            or record["source_id"] != output_scope.source_id
            or record["source_revision"] != output_scope.source_revision
            or record["source_rights_sha256"] != output_scope.source_rights_grant_sha256
            or record["source_rights_trust_config_sha256"] != source_rights.trust_config_sha256
            or record["source_rights_trust_status_sha256"] != source_rights.status_sha256
            or record["attempt_id"] != output_scope.build_attempt_id
            or record["generation_id"] != output_scope.generation_id
            or record["revision_id"] != output_scope.revision_id
            or record["output_inventory_sha256"] != output_scope.output_inventory_sha256
            or record["output_inventory_sha256"] != expected_inventory_sha
            or record["seal_raw_sha256"] != output_scope.seal_sha256
            or record["seal_raw_sha256"] != hashlib.sha256(seal_bytes).hexdigest()
            or record["model_inventory_sha256"] != output_scope.model_inventory_sha256
            or record["weights_sha256"] != output_scope.weights_sha256
            or record["processor_digest"] != output_scope.processor_digest
            or record["runtime_lock_sha256"] != output_scope.runtime_lock_sha256
            or record["effective_modality_config_sha256"] != output_scope.effective_modality_config_sha256
            or record["video_profile_fingerprint"] != output_scope.profile_fingerprint):
        raise ValueError("ORDINARY_BUILD_EVIDENCE_SCOPE_OR_OUTPUT_MISMATCH")

    reservation_root = _checked_reservation_root(_RESERVATION_ROOT, create=False)
    # This value becomes part of two filesystem paths. Validate its complete
    # identifier shape before either locator is constructed.
    reservation_path, claim_path = _ordinary_build_reservation_locators(
        reservation_root, record["derived_reservation_id"],
    )
    reservation_id = record["derived_reservation_id"]
    reservation_raw = _read_build_evidence_file(reservation_path)
    claim_raw = _read_build_evidence_file(claim_path)
    reservation_record = parse_canonical_json(reservation_raw)
    claim_record = parse_canonical_json(claim_raw)
    expected_reservation = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id, "signed_reservation_id": record["signed_reservation_id"],
        "release_sha256": record["release_sha256"],
        "trust_config_sha256": record["build_trust_config_sha256"],
        "status_sha256": record["build_trust_status_sha256"], "attempt_id": record["attempt_id"],
        "issuer_ref": reservation_record.get("issuer_ref"), "grant_id": reservation_record.get("grant_id"),
        "reserved_at": reservation_record.get("reserved_at"), "test_only": False,
    }
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id, "release_sha256": record["release_sha256"],
        "attempt_id": record["attempt_id"], "binding_sha256": record["precall_binding_sha256"],
        "claimed_at": claim_record.get("claimed_at"), "test_only": False,
    }
    if (record["reservation_record_sha256"] != hashlib.sha256(reservation_raw).hexdigest()
            or record["constructor_claim_sha256"] != hashlib.sha256(claim_raw).hexdigest()
            or reservation_record != expected_reservation or claim_record != expected_claim):
        raise ValueError("ORDINARY_BUILD_RESERVATION_OR_CONSTRUCTOR_CLAIM_MISMATCH")


def _open_video_database_snapshot(fd: int) -> sqlite3.Connection:
    # /dev/fd keeps SQLite on the already-opened, hashed file object while the
    # reader holds its cooperative shared lock; no second path lookup is used.
    os.lseek(fd, 0, os.SEEK_SET)
    connection = sqlite3.connect(f"file:/dev/fd/{fd}?mode=ro&immutable=1", uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _identity_from_persisted(paths: VideoRevisionPaths, generation_id: str,
                            revision_id: str, *, manifest_payload: bytes | None = None,
                            database_payload: bytes | None = None,
                            database_fd: int | None = None) -> VideoIdentity:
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
    connection = _open_video_database_snapshot(database_fd) if database_fd is not None else None
    source: Path | sqlite3.Connection = paths.database if connection is None else connection
    try:
        inventory = tuple({key: row[key] for key in _INVENTORY_FIELDS} for row in sorted(
            _read_manifest_inventory_from_database(source), key=lambda row: row["inventory_ordinal"]
        ))
        coverage = _read_manifest_coverage_from_database(source)
    finally:
        if connection is not None:
            connection.close()
    identity = build_video_identity(VideoBuildSpec(
        space=manifest["space"], policy=manifest["policy"],
        runtime_identity=generation["runtime_identity"], declared_inventory=inventory,
        expected_coverage=coverage, revision_id=revision_id,
        qualification_mode=generation["qualification_mode"],
        video_storage_schema_version=generation["video_storage_schema_version"],
        processor_receipt_schema_id=generation["processor_receipt_schema_id"],
        seal_receipt_schema_id=generation["seal_receipt_schema_id"],
        admission_receipt_schema_id=generation["admission_receipt_schema_id"],
    ))
    if identity.manifest != manifest:
        raise ValueError("VIDEO_MANIFEST_IDENTITY_INVALID")
    return identity


def publish_video_admission(paths: VideoRevisionPaths, seal: Mapping[str, object],
                            decision: AdmissionDecision,
                            expected_trust: AdmissionTrustExpectation) -> dict[str, object]:
    from persistent_local_index.storage import WriterLock

    if (type(decision) is not AdmissionDecision or type(decision.decision) is not str or decision.decision != "ADMITTED"
            or type(decision.trusted_authorization_ref) is not str or not decision.trusted_authorization_ref):
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("VIDEO_REAL_MODE_CANNOT_RECEIVE_ORDINARY_ADMISSION")
    if (expected_trust.video_generation_id, expected_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id")
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        stored_seal = parse_canonical_json(paths.seal_receipt.read_bytes())
        if canonical_json_bytes(dict(seal)) != paths.seal_receipt.read_bytes():
            raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
        identity = _identity_from_persisted(
            paths, expected_trust.video_generation_id, expected_trust.video_revision_id
        )
        _validate_seal_payload(paths, identity, stored_seal)
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": decision.decision,
            "trusted_authorization_ref": decision.trusted_authorization_ref,
        }
        if _admission_receipt_sha256(receipt) != expected_trust.admission_receipt_sha256:
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        payload = canonical_json_bytes(receipt)
        if paths.admission_receipt.exists():
            if paths.admission_receipt.read_bytes() != payload:
                raise ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT")
        else:
            _write_new_file(paths.admission_receipt, payload)
        return receipt


def _read_manifest_inventory_from_database(database: Path) -> tuple[dict[str, object], ...]:
    db = (database if isinstance(database, sqlite3.Connection) else
          sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True))
    try:
        return tuple(dict(zip(_INVENTORY_FIELDS, row)) for row in db.execute(
            "SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref FROM video_source_inventory ORDER BY inventory_ordinal"
        ))
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


def _read_manifest_coverage_from_database(database: Path | sqlite3.Connection) -> tuple[dict[str, object], ...]:
    db = (database if isinstance(database, sqlite3.Connection) else
          sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True))
    try:
        db.row_factory = sqlite3.Row
        bindings_by_ordinal: dict[int, list[dict[str, object]]] = {}
        for binding in db.execute(
            "SELECT expected_ordinal,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
            "FROM video_expected_occurrences ORDER BY expected_ordinal,occurrence_id"
        ):
            bindings_by_ordinal.setdefault(binding["expected_ordinal"], []).append({
                "occurrence_id": binding["occurrence_id"],
                "source_revision_id": binding["source_revision_id"],
                "authorization_ref": binding["authorization_ref"],
                "temporal_binding_sha256": binding["temporal_binding_sha256"],
            })
        result = []
        for row in db.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
            item = dict(row)
            item["occurrence_bindings"] = tuple(bindings_by_ordinal.get(row["expected_ordinal"], ()))
            result.append(item)
        return tuple(result)
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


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
    if type(trusted_authorization_ref) is not str or not trusted_authorization_ref:
        raise ValueError("VIDEO_PROVISIONAL_AUTH_REF_REQUIRED")
    with WriterLock(paths.lock):
        stored_seal = parse_canonical_json(paths.seal_receipt.read_bytes())
        if canonical_json_bytes(dict(seal)) != paths.seal_receipt.read_bytes():
            raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
        identity = _identity_from_persisted(paths, str(seal["generation_id"]), str(seal["revision_id"]))
        _validate_seal_payload(paths, identity, stored_seal)
        receipt = {
            "schema_id": "vip07.video-provisional-qualification-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(seal))),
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
    paths: VideoRevisionPaths, seal: Mapping[str, object], *,
    build_authority_sha256: str, trusted_authorization_ref: str,
) -> tuple[dict[str, object], str]:
    """Publish a distinct pilot-only receipt after the immutable seal exists."""
    _require_digest(build_authority_sha256, "PILOT_BUILD_AUTHORITY_SHA256")
    if type(trusted_authorization_ref) is not str or not trusted_authorization_ref:
        raise ValueError("PILOT_TRUSTED_AUTHORIZATION_REF_INVALID")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("PILOT_ADMISSION_MODEL_FREE_ONLY")
    if any(not path.is_file() for path in (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)):
        raise ValueError("PILOT_ADMISSION_SEALED_ARTIFACTS_MISSING")
    seal_bytes = paths.seal_receipt.read_bytes()
    if parse_canonical_json(seal_bytes) != dict(seal):
        raise ValueError("PILOT_ADMISSION_SEAL_MISMATCH")
    inventory = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in (
        ("manifest", paths.manifest), ("database", paths.database),
        ("vectors", paths.vectors), ("seal", paths.seal_receipt),
    )}
    receipt = {
        "schema_id": "vip07.pilot-video-admission-receipt.v1",
        "generation_id": seal["generation_id"],
        "revision_id": seal["revision_id"],
        "build_authority_sha256": build_authority_sha256,
        "artifact_inventory": inventory,
        "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(seal))),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "PILOT_ONLY_ADMITTED",
        "trusted_authorization_ref": trusted_authorization_ref,
    }
    digest = _pilot_admission_receipt_sha256(receipt)
    payload = canonical_json_bytes(receipt)
    if paths.admission_receipt.exists():
        if paths.admission_receipt.read_bytes() != payload:
            raise ValueError("PILOT_ADMISSION_RECEIPT_CONFLICT")
    else:
        _write_new_file(paths.admission_receipt, payload)
    return receipt, digest


_ACTUAL_PILOT_AUTHORITY_FIELDS = frozenset({
    "authorization_digest", "authorization_ref", "execution_identity_sha256",
    "build_authority_sha256", "source_window_authorization_sha256",
    "runtime_representation_identity_sha256", "output_evidence_sha256",
})


def _reconcile_actual_pilot_output_commitments(
    verified_authority: Mapping[str, object], observed_output: Mapping[str, object],
) -> dict[str, str]:
    """Keep the five R239/R240 commitments distinct and bind signed output to observed bytes."""
    observed_fields = {
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    }
    if set(verified_authority) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    if set(observed_output) != observed_fields:
        raise ValueError("ACTUAL_PILOT_OBSERVED_OUTPUT_IDENTITY_INVALID")
    claims = {
        key: verified_authority[key] for key in (
            "runtime_representation_identity_sha256", "source_window_authorization_sha256",
            "output_evidence_sha256",
        )
    }
    claims.update(observed_output)
    for key, value in claims.items():
        _require_digest(value, "ACTUAL_PILOT_" + key.upper())
    if claims["output_evidence_sha256"] != claims["execution_output_evidence_sha256"]:
        raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    return claims


def _reconcile_pilot_build_to_authenticated_snapshot(
    build_authority: object, snapshot: "AdmittedVideoRevisionSnapshot",
) -> dict[str, str]:
    """Reconcile an independently verified BUILD envelope with authenticated persisted bytes."""
    from vip_fvs.pilot_authority import PilotBuildAuthority

    if type(build_authority) is not PilotBuildAuthority or type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_BUILD_SNAPSHOT_RECONCILIATION_INPUT_INVALID")
    if (snapshot._seal is not _ADMITTED_VIDEO_SNAPSHOT_SEAL
            or snapshot.authentication_sha256 != _authenticated_snapshot_digest(snapshot)):
        raise ValueError("PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED")
    payload = build_authority.payload
    generation = dict(snapshot.generation)
    inventory = tuple(_detached_json_value(item) for item in snapshot.declared_inventory)
    coverage = tuple(_detached_json_value(item) for item in snapshot.expected_coverage)
    if not generation or not inventory or not coverage or set(snapshot.artifact_commitments) != {
        "manifest", "database", "vectors", "seal", "admission",
    }:
        raise ValueError("PILOT_BUILD_SNAPSHOT_EVIDENCE_INCOMPLETE")
    for value in snapshot.artifact_commitments.values():
        _require_digest(value, "PILOT_AUTHENTICATED_ARTIFACT_COMMITMENT")
    identity = {
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "space_id": snapshot.video_space_id,
        "policy_id": generation.get("video_policy_id"),
        "declared_inventory_sha256": generation.get("declared_inventory_sha256"),
        "expected_coverage_sha256": generation.get("expected_coverage_sha256"),
    }
    if (generation.get("video_space_id") != snapshot.video_space_id
            or generation.get("video_policy_id") != identity["policy_id"]
            or generation.get("runtime_identity") != snapshot.runtime_identity):
        raise ValueError("PILOT_BUILD_INDEX_IDENTITY_MISMATCH")
    if payload.get("planned_index", {}).get("identity") != identity:
        raise ValueError("PILOT_BUILD_INDEX_IDENTITY_MISMATCH")
    assets = payload.get("corpus", {}).get("assets")
    asset_map: dict[tuple[str, str], str] = {}
    for item in inventory:
        key = (item["source_sha256"], item["source_revision_id"])
        if key in asset_map and asset_map[key] != item["authorization_ref"]:
            raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
        asset_map[key] = item["authorization_ref"]
    expected_assets = sorted((source, revision, auth_ref) for (source, revision), auth_ref in asset_map.items())
    if (type(assets) not in (list, tuple)
            or sorted((item.get("source_sha256"), item.get("source_revision_id"), item.get("authorization_ref"))
                      for item in assets) != expected_assets
            or payload.get("corpus", {}).get("declared_inventory_sha256") != identity["declared_inventory_sha256"]):
        raise ValueError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
    if payload.get("representation", {}).get("profile_fingerprint") != snapshot.runtime_identity:
        raise ValueError("PILOT_BUILD_REPRESENTATION_MISMATCH")
    policy = dict(snapshot.policy)
    sampling = payload.get("sampling", {})
    if any(sampling.get(key) != policy.get(source) for key, source in (
        ("window_construction_id", "window_construction_id"),
        ("sampling_policy_id", "sampling_policy_id"),
        ("sampling_policy_version", "sampling_policy_version"),
    )):
        raise ValueError("PILOT_BUILD_SAMPLING_POLICY_MISMATCH")
    expected_windows = tuple(item["window_fingerprint"] for item in coverage)
    if tuple(payload.get("planned_index", {}).get("window_fingerprints", ())) != expected_windows:
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    observed_windows = tuple(
        record.metadata.get("window_fingerprint") for record in sorted(snapshot.records, key=lambda row: row.expected_ordinal)
    )
    if (observed_windows != expected_windows or len(snapshot.records) != len(expected_windows)
            or len(snapshot.vectors) != len(snapshot.records)):
        raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    coverage_fields = (
        "window_fingerprint", "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
        "timebase_num", "timebase_den", "construction_id", "sampling_policy_id", "sampling_policy_version",
    )
    for row, expected in zip(sorted(snapshot.records, key=lambda item: item.expected_ordinal), coverage):
        if (row.expected_ordinal != expected["expected_ordinal"]
                or any(row.metadata.get(key) != expected[key] for key in coverage_fields)
                or tuple(sorted((vars(item)["occurrence_id"], vars(item)["source_revision_id"],
                                 vars(item)["authorization_ref"], vars(item)["temporal_binding_sha256"])
                                for item in row.occurrence_bindings))
                != tuple(sorted((item["occurrence_id"], item["source_revision_id"],
                                 item["authorization_ref"], item["temporal_binding_sha256"])
                                for item in expected["occurrence_bindings"]))):
            raise ValueError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    seal_fields = {
        "schema_id", "generation_id", "revision_id", "space_id", "policy_id", "d01_fingerprint",
        "declared_inventory_sha256", "expected_coverage_sha256", "immutable_manifest_sha256",
        "logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256", "vector_dimension",
        "vector_dtype", "normalization_tolerance", "committed_window_count", "committed_vector_bytes",
        "coverage_state", "qualification_mode",
    }
    if set(snapshot.seal) != seal_fields:
        raise ValueError("PILOT_BUILD_SNAPSHOT_EVIDENCE_INCOMPLETE")
    canonical_artifact_inventory = {
        key: snapshot.artifact_commitments[key] for key in ("manifest", "database", "vectors", "seal")
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity=snapshot.runtime_identity, space=snapshot.space, policy=snapshot.policy,
        declared_inventory=inventory, expected_coverage=coverage, seal=snapshot.seal,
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


def _verify_actual_pilot_authority(authorization: object, verifier: object) -> dict[str, object]:
    from vip_fvs import pilot_authority

    if verifier is not pilot_authority.verify_actual_pilot_operational_authority:
        raise ValueError("ACTUAL_PILOT_TRUSTED_VERIFIER_REQUIRED")
    if (type(authorization) is pilot_authority.VerifiedPilotOperationalRelease
            and authorization.test_only):
        try:
            verifier(authorization)
        except Exception as exc:
            raise ValueError("ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID") from exc
    if type(authorization) is not pilot_authority.VerifiedPilotOutputAttestation:
        raise ValueError("ACTUAL_PILOT_OUTPUT_ATTESTATION_REQUIRED")
    try:
        verified = verifier(authorization)
    except Exception as exc:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID") from exc
    if not isinstance(verified, Mapping) or set(verified) != _ACTUAL_PILOT_AUTHORITY_FIELDS:
        raise ValueError("ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID")
    for key in _ACTUAL_PILOT_AUTHORITY_FIELDS - {"authorization_ref"}:
        _require_digest(verified[key], "ACTUAL_PILOT_" + key.upper())
    if type(verified["authorization_ref"]) is not str or not verified["authorization_ref"]:
        raise ValueError("ACTUAL_PILOT_AUTHORIZATION_REF_INVALID")
    return dict(verified)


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
    if any(not path.is_file() for path in (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)):
        raise ValueError("ACTUAL_PILOT_SEALED_ARTIFACTS_MISSING")
    with WriterLock(paths.lock):
        seal_bytes = paths.seal_receipt.read_bytes()
        if parse_canonical_json(seal_bytes) != dict(seal):
            raise ValueError("ACTUAL_PILOT_SEAL_MISMATCH")
        identity = _identity_from_persisted(paths, str(seal["generation_id"]), str(seal["revision_id"]))
        _validate_seal_payload(paths, identity, dict(seal))
        if identity.generation.get("qualification_mode") != "REAL_EG2":
            raise ValueError("ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED")
        inventory = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in (
            ("manifest", paths.manifest), ("database", paths.database),
            ("vectors", paths.vectors), ("seal", paths.seal_receipt),
        )}
        observed = observed_pilot_artifact_identities(
            runtime_identity=str(identity.generation["runtime_identity"]),
            space=identity.space, policy=identity.policy,
            declared_inventory=identity.declared_inventory, expected_coverage=identity.expected_coverage,
            seal=seal, artifact_inventory=inventory,
        )
        reconciled = _reconcile_actual_pilot_output_commitments(verified, observed)
        if (verified["output_evidence_sha256"] != output_evidence_sha256
                or reconciled["execution_output_evidence_sha256"] != output_evidence_sha256):
            raise ValueError("ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
        receipt = {
            "schema_id": "vip07.actual-pilot-video-admission-receipt.v1",
            "generation_id": seal["generation_id"], "revision_id": seal["revision_id"],
            "operational_authorization": verified,
            **reconciled,
            "artifact_inventory": inventory,
            "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE", "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
        }
        if set(receipt) != _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS:
            raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS_INVALID")
        payload = canonical_json_bytes(receipt)
        if paths.admission_receipt.exists():
            if paths.admission_receipt.read_bytes() != payload:
                raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_CONFLICT")
        else:
            _write_new_file(paths.admission_receipt, payload)
        return receipt, _actual_pilot_admission_receipt_sha256(receipt)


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
    from vip_fvs.local_semantic import RealEG2Profile
    from vip_fvs.representation_admission import (
        AdmissionDisposition,
        RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )

    if (type(decision) is not AdmissionDecision or type(decision.decision) is not str or decision.decision != "ADMITTED"
            or type(decision.trusted_authorization_ref) is not str or not decision.trusted_authorization_ref):
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", None) != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_ADMISSION_MODE_REQUIRED")
    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_MODE_REQUIRED")
    if type(representation_evidence) is not RealEG2RepresentationEvidence:
        raise ValueError("REAL_EG2_REPRESENTATION_EVIDENCE_REQUIRED")
    if type(representation_evidence.profile) is not RealEG2Profile or representation_evidence.profile.representation_kind != "VIDEO_WINDOW":
        raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
    _require_digest(expected_profile_fingerprint, "REAL_EG2_PROFILE_FINGERPRINT")
    if (representation_evidence.expected_profile_fingerprint != expected_profile_fingerprint
            or representation_evidence.profile.profile_fingerprint != expected_profile_fingerprint):
        raise ValueError("VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    rep_decision = decide_real_eg2_representation_admission(representation_evidence)
    if rep_decision.disposition != AdmissionDisposition.VERIFIED_REUSE:
        raise ValueError(f"REAL_EG2_REPRESENTATION_NOT_VERIFIED:{rep_decision.reason}")
    _require_digest(representation_evidence.expected_receipt_sha256, "REAL_EG2_QUALIFICATION_RECEIPT_SHA256")
    if (expected_trust.video_generation_id, expected_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id")
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    if expected_trust.admission_receipt_sha256 is not None:
        _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        stored_seal = parse_canonical_json(paths.seal_receipt.read_bytes())
        if canonical_json_bytes(dict(seal)) != paths.seal_receipt.read_bytes():
            raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
        identity = _identity_from_persisted(
            paths, expected_trust.video_generation_id, expected_trust.video_revision_id
        )
        _validate_seal_payload(paths, identity, stored_seal)
        profile = representation_evidence.profile
        if (identity.generation.get("runtime_identity") != expected_profile_fingerprint
                or identity.space.get("model_identity") != profile.model_identity
                or identity.space.get("processor_identity") != profile.processor_identity
                or identity.space.get("encoder_contract_id") != profile.encoder_contract_id
                or identity.space.get("dimension") != profile.dimension
                or identity.space.get("normalization_tolerance") != profile.normalization_tolerance):
            raise ValueError("VIDEO_REAL_EG2_GENERATION_PROFILE_MISMATCH")
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": decision.decision,
            "trusted_authorization_ref": decision.trusted_authorization_ref,
            "qualification_mode": "REAL_EG2",
            "profile_fingerprint": expected_profile_fingerprint,
            "qualification_receipt_sha256": representation_evidence.expected_receipt_sha256,
        }
        digest = _admission_receipt_sha256(receipt)
        if (expected_trust.admission_receipt_sha256 is not None
                and digest != expected_trust.admission_receipt_sha256):
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        payload = canonical_json_bytes(receipt)
        if paths.admission_receipt.exists():
            if paths.admission_receipt.read_bytes() != payload:
                raise ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT")
        else:
            _write_new_file(paths.admission_receipt, payload)
        return receipt, digest


def publish_ordinary_v2_video_admission(
    paths: VideoRevisionPaths,
    *, commitment: object,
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
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1, OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence, VerifiedSourceRights,
        require_ordinary_v2_commitment_matches_proofs, verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    if (type(commitment) is not OrdinaryV2AdmissionCommitmentV1
            or type(source_rights) is not VerifiedSourceRights
            or type(output_evidence) is not VerifiedOrdinaryV2OutputEvidence):
        raise OrdinaryV2AdmissionDenied("ordinary V2 admission requires verifier-issued external proofs")
    if source_rights.test_only or output_evidence.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot publish ordinary V2 admission")
    if (source_rights.envelope_sha256 != commitment.source_rights_grant_sha256
            or output_evidence.envelope_sha256 != commitment.output_attestation_sha256):
        raise OrdinaryV2AdmissionDenied("ordinary V2 proof digest differs from independent expectation")
    verified_rights = verify_ordinary_v2_source_rights(
        source_rights.envelope_bytes, expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=source_rights_expected_scope, trust=source_rights_trust, now_utc=now_utc,
    )
    verified_output = verify_ordinary_v2_output_attestation(
        output_evidence.envelope_bytes, expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=output_expected_scope, trust=output_trust, now_utc=now_utc,
    )
    require_ordinary_v2_commitment_matches_proofs(commitment, verified_rights, verified_output)
    if verified_rights.test_only or verified_output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only trust cannot publish ordinary V2 admission")

    with WriterLock(paths.lock):
        stored_seal_bytes = paths.seal_receipt.read_bytes()
        seal = parse_canonical_json(stored_seal_bytes)
        identity = _identity_from_persisted(paths, commitment.generation_id, commitment.revision_id)
        index_root = paths.root.parents[2]
        try:
            canonical_index_root = index_root.resolve(strict=True)
        except OSError as exc:
            raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
        if (identity.generation.get("qualification_mode") != "REAL_EG2"
                or identity.generation.get("admission_receipt_schema_id") != "vip07.video-admission-receipt.v2"
                or str(index_root) != str(canonical_index_root)
                or str(canonical_index_root) != commitment.index_root_id):
            raise OrdinaryV2AdmissionDenied("candidate is not the exact ordinary V2 video revision")
        _validate_seal_payload(paths, identity, seal)
        artifact_inventory = {
            "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
            "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
            "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
            "seal": hashlib.sha256(stored_seal_bytes).hexdigest(),
        }
        output_scope = verified_output.payload.scope
        if (hashlib.sha256(canonical_json_bytes(artifact_inventory)).hexdigest() != output_scope.output_inventory_sha256
                or artifact_inventory["seal"] != output_scope.seal_sha256
                or artifact_inventory["vectors"] != commitment.vector_inventory_sha256
                or (identity.video_generation_id, identity.video_revision_id)
                != (commitment.generation_id, commitment.revision_id)):
            raise OrdinaryV2AdmissionDenied("sealed ordinary V2 artifacts differ from signed output evidence")
        try:
            _verify_persisted_ordinary_build_evidence(
                paths, output_scope, artifact_inventory, stored_seal_bytes, verified_rights,
            )
        except (OSError, TypeError, ValueError) as exc:
            raise OrdinaryV2AdmissionDenied("ordinary V2 BUILD completion evidence is missing or mismatched") from exc
        receipt = {
            **{key: value for key, value in commitment.to_dict().items() if key != "admission_receipt_sha256"},
            "schema_id": "vip07.video-admission-receipt.v2",
            "output_inventory_sha256": output_scope.output_inventory_sha256,
            "artifact_inventory": artifact_inventory,
            "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(seal)),
            "immutable_manifest_sha256": identity.immutable_manifest_sha256,
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE", "decision": "ADMITTED",
        }
        if set(receipt) != _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS:
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission receipt schema mismatch")
        payload = canonical_json_bytes(receipt)
        digest = hashlib.sha256(payload).hexdigest()
        if digest != commitment.admission_receipt_sha256:
            raise OrdinaryV2AdmissionDenied("ordinary V2 receipt digest differs from independent expectation")
        if paths.admission_receipt.exists():
            if paths.admission_receipt.read_bytes() != payload:
                raise OrdinaryV2AdmissionDenied("ordinary V2 admission receipt conflict")
        else:
            _write_new_file(paths.admission_receipt, payload)
        return receipt, digest


def _verify_admitted_video_revision_snapshot(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
    payloads: Mapping[str, bytes] | None = None,
    *, database_fd: int | None = None,
    vectors_fd: int | None = None,
    captured: _CapturedAdmittedVideoArtifacts | None = None,
    allow_provisional: bool = False,
    allow_pilot: bool = False,
    allow_actual_pilot: bool = False,
    allow_ordinary_v2: bool = False,
) -> dict[str, object]:
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    pilot = type(expected_trust) is PilotAdmissionTrustExpectation
    actual_pilot = type(expected_trust) is ActualPilotAdmissionTrustExpectation
    personal_local = type(expected_trust) is PersonalLocalAdmissionTrustExpectation
    if (type(expected_trust) is not AdmissionTrustExpectation
            and not (allow_pilot and pilot)
            and not (allow_actual_pilot and actual_pilot)
            and not personal_local):
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if (type(expected_trust.video_generation_id) is not str
            or type(expected_trust.video_revision_id) is not str):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_INVALID")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    expected_paths = video_revision_paths(
        paths.root.parents[2], expected_trust.video_generation_id, expected_trust.video_revision_id
    )
    if expected_paths.root != paths.root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    has_precaptured = captured is not None or payloads is not None
    if not has_precaptured and (not paths.manifest.is_file() or not paths.database.is_file() or not paths.vectors.is_file()):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if not has_precaptured and (not paths.seal_receipt.is_file() or not paths.admission_receipt.is_file()):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(paths.database) + suffix).exists():
            raise ValueError("VIDEO_READONLY_SQLITE_SIDECAR_PRESENT")
    try:
        if captured is not None:
            manifest_bytes = captured.small_payloads["manifest"]
            seal_bytes = captured.small_payloads["seal"]
            admission_bytes = captured.small_payloads["admission"]
            manifest_sha256 = captured.digests["manifest"]
            database_sha256 = captured.digests["database"]
            vector_sha256 = captured.digests["vectors"]
            seal_sha256 = captured.digests["seal"]
            vector_size = captured.sizes["vectors"]
            database_fd = captured.database_fd
            vectors_fd = captured.vectors_fd
            database_bytes = None
            vector_bytes = None
        elif payloads is not None:
            manifest_bytes = payloads["manifest"]
            database_bytes = payloads["database"]
            vector_bytes = payloads["vectors"]
            seal_bytes = payloads["seal"]
            admission_bytes = payloads["admission"]
            manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
            database_sha256 = hashlib.sha256(database_bytes).hexdigest()
            vector_sha256 = hashlib.sha256(vector_bytes).hexdigest()
            seal_sha256 = hashlib.sha256(seal_bytes).hexdigest()
            vector_size = len(vector_bytes)
        else:
            manifest_bytes = paths.manifest.read_bytes()
            seal_bytes = paths.seal_receipt.read_bytes()
            admission_bytes = paths.admission_receipt.read_bytes()
            manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
            database_sha256, _ = _stream_sha256_path(paths.database)
            vector_sha256, vector_size = _stream_sha256_path(paths.vectors)
            seal_sha256 = hashlib.sha256(seal_bytes).hexdigest()
            database_bytes = None
            vector_bytes = None
        manifest = parse_canonical_json(manifest_bytes)
        seal = parse_canonical_json(seal_bytes)
        admission = parse_canonical_json(admission_bytes)
    except ValueError as exc:
        raise ValueError("VIDEO_ADMISSION_RECORD_INVALID") from exc
    receipt_digest = (hashlib.sha256(canonical_json_bytes(admission)).hexdigest() if allow_ordinary_v2 else
                      _actual_pilot_admission_receipt_sha256(admission) if actual_pilot or personal_local else
                      _pilot_admission_receipt_sha256(admission) if pilot else
                      _admission_receipt_sha256(admission))
    if receipt_digest != expected_trust.admission_receipt_sha256:
        raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
    expected_mode = ("REAL_EG2" if allow_ordinary_v2 or actual_pilot or personal_local else "SYNTHETIC" if pilot else
                     "REAL_EG2" if allow_provisional else
                     getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC"))
    if expected_mode not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    if not allow_provisional and getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    expected_admission_keys = (_ORDINARY_V2_ADMISSION_RECEIPT_FIELDS if allow_ordinary_v2 else {
        *_ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS,
    } if actual_pilot or personal_local else {
        "schema_id", "generation_id", "revision_id", "build_authority_sha256", "artifact_inventory",
        "seal_receipt_sha256", "immutable_manifest_sha256", "logical_records_sha256",
        "coverage_state", "decision", "trusted_authorization_ref",
    } if pilot else {
        "schema_id", "generation_id", "revision_id", "seal_receipt_sha256", "immutable_manifest_sha256",
        "logical_records_sha256", "coverage_state", "decision", "trusted_authorization_ref",
    })
    if (not actual_pilot and not personal_local and not allow_provisional
            and not allow_ordinary_v2 and expected_mode == "REAL_EG2"):
        expected_admission_keys = expected_admission_keys | {
            "qualification_mode", "profile_fingerprint", "qualification_receipt_sha256",
        }
    if set(seal) != {
        "schema_id", "generation_id", "revision_id", "space_id", "policy_id", "d01_fingerprint",
        "declared_inventory_sha256", "expected_coverage_sha256", "immutable_manifest_sha256",
        "logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256", "vector_dimension",
        "vector_dtype", "normalization_tolerance", "committed_window_count", "committed_vector_bytes",
        "coverage_state", "qualification_mode",
    } or set(admission) != expected_admission_keys:
        raise ValueError("VIDEO_ADMISSION_RECORD_FIELDS_INVALID")
    if seal.get("schema_id") != "vip07.video-seal-receipt.v1" or seal.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")
    if actual_pilot:
        verified_authority = _verify_actual_pilot_authority(
            expected_trust.operational_authorization, expected_trust.operational_authority_verifier
        )
        if (admission.get("schema_id") != "vip07.actual-pilot-video-admission-receipt.v1"
                or admission.get("decision") != "ACTUAL_PILOT_ONLY_ADMITTED"
                or admission.get("coverage_state") != "COMPLETE"
                or admission.get("operational_authorization") != verified_authority
                or admission.get("runtime_representation_identity_sha256") != verified_authority["runtime_representation_identity_sha256"]
                or admission.get("source_window_authorization_sha256") != verified_authority["source_window_authorization_sha256"]):
            raise ValueError("VIDEO_ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")
        _require_digest(admission.get("output_evidence_sha256"), "ACTUAL_PILOT_OUTPUT_EVIDENCE_SHA256")
        _require_digest(admission.get("execution_output_evidence_sha256"),
                        "ACTUAL_PILOT_EXECUTION_OUTPUT_EVIDENCE_SHA256")
    elif personal_local:
        operational_identity = admission.get("operational_authorization")
        expected_operational_identity_fields = {
            "authorization_digest", "authorization_ref", "build_authority_sha256",
            "execution_identity_sha256", "output_evidence_sha256",
            "runtime_representation_identity_sha256", "source_window_authorization_sha256",
        }
        if (admission.get("schema_id") != "vip07.actual-pilot-video-admission-receipt.v1"
                or admission.get("decision") != "ACTUAL_PILOT_ONLY_ADMITTED"
                or admission.get("coverage_state") != "COMPLETE"
                or type(operational_identity) is not dict
                or set(operational_identity) != expected_operational_identity_fields):
            raise ValueError("PERSONAL_LOCAL_HISTORICAL_ADMISSION_INVALID")
        for key in ("output_evidence_sha256", "execution_output_evidence_sha256",
                    "runtime_representation_identity_sha256", "source_window_authorization_sha256"):
            _require_digest(admission.get(key), "PERSONAL_LOCAL_" + key.upper())
        for key in ("authorization_digest", "build_authority_sha256", "execution_identity_sha256",
                    "output_evidence_sha256", "runtime_representation_identity_sha256",
                    "source_window_authorization_sha256"):
            _require_digest(operational_identity.get(key), "PERSONAL_LOCAL_ORIGINAL_" + key.upper())
        if (operational_identity.get("output_evidence_sha256") != admission.get("output_evidence_sha256")
                or admission.get("execution_output_evidence_sha256") != admission.get("output_evidence_sha256")
                or operational_identity.get("runtime_representation_identity_sha256")
                != admission.get("runtime_representation_identity_sha256")
                or operational_identity.get("source_window_authorization_sha256")
                != admission.get("source_window_authorization_sha256")):
            raise ValueError("PERSONAL_LOCAL_HISTORICAL_EVIDENCE_IDENTITY_MISMATCH")
    elif pilot:
        if (admission.get("schema_id") != "vip07.pilot-video-admission-receipt.v1"
                or admission.get("decision") != "PILOT_ONLY_ADMITTED"
                or admission.get("coverage_state") != "COMPLETE"
                or admission.get("build_authority_sha256") != expected_trust.build_authority_sha256):
            raise ValueError("VIDEO_PILOT_ADMISSION_RECEIPT_INVALID")
    elif allow_provisional:
        if (admission.get("schema_id") != "vip07.video-provisional-qualification-receipt.v1"
                or admission.get("decision") != "PROVISIONAL_QUALIFICATION"
                or admission.get("coverage_state") != "COMPLETE"
                or not admission.get("trusted_authorization_ref")):
            raise ValueError("VIDEO_PROVISIONAL_RECEIPT_INVALID")
    elif allow_ordinary_v2:
        if (admission.get("schema_id") != "vip07.video-admission-receipt.v2"
                or admission.get("decision") != "ADMITTED"
                or admission.get("coverage_state") != "COMPLETE"
                or admission.get("representation_version") != "direct-modality-v2"):
            raise ValueError("VIDEO_ORDINARY_V2_ADMISSION_RECEIPT_INVALID")
    elif (admission.get("schema_id") != "vip07.video-admission-receipt.v1"
          or admission.get("decision") != "ADMITTED"
          or admission.get("coverage_state") != "COMPLETE"
          or not admission.get("trusted_authorization_ref")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")
    elif expected_mode == "REAL_EG2" and admission.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")
    if ((not actual_pilot and not personal_local and not allow_ordinary_v2
         and type(admission.get("trusted_authorization_ref")) is not str)
            or type(admission.get("decision")) is not str or type(admission.get("coverage_state")) is not str):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_FIELDS_INVALID")
    if (manifest.get("video_generation_id"), manifest.get("video_revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id
    ):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
    if set(manifest) != {"schema_id", "video_generation_id", "video_revision_id", "video_space_id", "video_policy_id", "space", "policy", "generation"} or manifest.get("schema_id") != "vip07.video-manifest.v1":
        raise ValueError("VIDEO_MANIFEST_FIELDS_INVALID")
    generation = manifest.get("generation")
    if type(generation) is not dict or set(generation) != set(_GENERATION_FIELDS) or generation.get("schema_id") != "vip07.video-generation.v1":
        raise ValueError("VIDEO_GENERATION_FIELDS_INVALID")
    identity = _identity_from_persisted(
        paths, expected_trust.video_generation_id, expected_trust.video_revision_id,
        manifest_payload=manifest_bytes if has_precaptured else None,
        database_payload=database_bytes,
        database_fd=database_fd,
    )
    if identity.generation.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_GENERATION_MODE_MISMATCH")
    if not allow_provisional and expected_mode == "REAL_EG2" and not actual_pilot and not personal_local:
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
    if _domain_sha(b"VIP07:VIDEO-MANIFEST:v1\x00", canonical_json_bytes(manifest)) != seal.get("immutable_manifest_sha256"):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    _validate_seal_payload(
        paths, identity, seal,
        manifest_payload=manifest_bytes if has_precaptured else None,
        seal_payload=seal_bytes if has_precaptured else None,
        database_payload=database_bytes,
        vector_payload=vector_bytes,
        database_sha256=database_sha256,
        vector_sha256=vector_sha256,
        vector_size=vector_size,
        database_fd=database_fd,
        vectors_fd=vectors_fd,
    )
    if (seal.get("generation_id"), seal.get("revision_id")) != (
        expected_trust.video_generation_id, expected_trust.video_revision_id
    ):
        raise ValueError("VIDEO_SEAL_IDENTITY_MISMATCH")
    expected_seal_fields = {
        "space_id": identity.video_space_id, "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "vector_dimension": identity.space["dimension"], "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
        "coverage_state": "COMPLETE", "qualification_mode": identity.generation["qualification_mode"],
    }
    if any(seal.get(key) != value or type(seal.get(key)) is not type(value) for key, value in expected_seal_fields.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    for key in ("committed_window_count", "committed_vector_bytes"):
        if type(seal.get(key)) is not int or seal[key] < 0:
            raise ValueError("VIDEO_SEAL_COUNT_INVALID")
    for key in ("logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256"):
        _require_digest(seal.get(key), f"SEAL_{key.upper()}")
    if (admission.get("generation_id"), admission.get("revision_id"), admission.get("immutable_manifest_sha256"), admission.get("logical_records_sha256"), admission.get("coverage_state")) != (
        identity.video_generation_id, identity.video_revision_id, identity.immutable_manifest_sha256,
        seal.get("logical_records_sha256"), "COMPLETE",
    ):
        raise ValueError("VIDEO_ADMISSION_IDENTITY_INVALID")
    if _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(seal)) != admission.get("seal_receipt_sha256"):
        raise ValueError("VIDEO_SEAL_RECEIPT_DIGEST_MISMATCH")
    if database_sha256 != seal.get("sqlite_file_sha256") or vector_sha256 != seal.get("vector_file_sha256"):
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")
    if pilot or actual_pilot or personal_local or allow_ordinary_v2:
        inventory = admission.get("artifact_inventory")
        actual_inventory = {
            "manifest": manifest_sha256,
            "database": database_sha256,
            "vectors": vector_sha256,
            "seal": seal_sha256,
        }
        if type(inventory) is not dict or inventory != actual_inventory:
            raise ValueError("VIDEO_ADMITTED_ARTIFACT_INVENTORY_MISMATCH")
        if allow_ordinary_v2 and hashlib.sha256(canonical_json_bytes(actual_inventory)).hexdigest() != admission.get("output_inventory_sha256"):
            # The scope is verified by the independent output verifier; its
            # output inventory digest binds this exact sealed artifact set.
            raise ValueError("VIDEO_ORDINARY_V2_OUTPUT_INVENTORY_MISMATCH")
    if personal_local:
        expected_commitments = expected_trust.artifact_commitments
        if (actual_inventory != expected_commitments
                or expected_trust.video_generation_id != identity.video_generation_id
                or expected_trust.video_revision_id != identity.video_revision_id
                or expected_trust.model_identity != identity.generation.get("runtime_identity")
                or admission.get("runtime_representation_identity_sha256") != expected_trust.model_identity):
            raise ValueError("PERSONAL_LOCAL_INDEX_ANCHOR_MISMATCH")
    if actual_pilot:
        observed = observed_pilot_artifact_identities(
            runtime_identity=str(identity.generation["runtime_identity"]),
            space=identity.space, policy=identity.policy,
            declared_inventory=identity.declared_inventory,
            expected_coverage=identity.expected_coverage,
            seal=seal, artifact_inventory=actual_inventory,
        )
        reconciled = _reconcile_actual_pilot_output_commitments(verified_authority, observed)
        if any(admission.get(key) != value for key, value in reconciled.items()):
            raise ValueError("VIDEO_ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH")
    db = (_open_video_database_snapshot(database_fd) if database_fd is not None else
          sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True))
    db.row_factory = sqlite3.Row
    try:
        state = db.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
        rows, committed_vector_bytes = _video_committed_counts(db)
        _require_video_geometry(rows, committed_vector_bytes, seal["vector_dimension"] * 4)
        if state["qualification_mode"] != identity.generation["qualification_mode"] or rows != seal["committed_window_count"] or committed_vector_bytes != seal["committed_vector_bytes"]:
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        store = VideoStore(paths, identity, db, object())
        _validate_complete_revision(
            store, rows, committed_vector_bytes,
            vector_payload=vector_bytes, vectors_fd=vectors_fd,
        )
        if vector_size != committed_vector_bytes or committed_vector_bytes != rows * identity.space["dimension"] * 4:
            raise ValueError("VIDEO_SEALED_VECTOR_LENGTH_MISMATCH")
        if _logical_records_sha256(db) != seal.get("logical_records_sha256"):
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()
    return {"generation_id": expected_trust.video_generation_id,
            "revision_id": expected_trust.video_revision_id,
            "coverage_state": "COMPLETE", "decision": "ADMITTED"}


def verify_admitted_video_revision(paths: VideoRevisionPaths,
                                   expected_trust: AdmissionTrustExpectation) -> dict[str, object]:
    return _verify_admitted_video_revision_snapshot(paths, expected_trust)


STREAM_HASH_CHUNK_BYTES = 1024 * 1024
_VECTOR_NORM_CHUNK_ROWS = 4096
MAX_ADMITTED_VIDEO_METADATA_BYTES = 64 * 1024 * 1024
_BOUNDED_METADATA_ARTIFACT_KEYS = frozenset({"manifest", "seal", "admission"})


def _stream_sha256_fd(fd: int, *, chunk_size: int = STREAM_HASH_CHUNK_BYTES) -> tuple[str, int]:
    """Stream-hash an open file descriptor in bounded chunks without buffering it in RAM."""
    os.lseek(fd, 0, os.SEEK_SET)
    hasher = hashlib.sha256()
    total = 0
    while True:
        chunk = os.read(fd, chunk_size)
        if not chunk:
            break
        hasher.update(chunk)
        total += len(chunk)
    return hasher.hexdigest(), total


def _stream_sha256_path(path: Path, *, chunk_size: int = STREAM_HASH_CHUNK_BYTES) -> tuple[str, int]:
    """Open path with O_RDONLY | O_NOFOLLOW and stream-hash in bounded chunks."""
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, os.O_RDONLY | nofollow)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
        return _stream_sha256_fd(fd, chunk_size=chunk_size)
    finally:
        os.close(fd)


class ReadOnlyVectorSequence(ABCSequence):
    """Read-only sequence view over one contiguous float32 vector buffer."""

    __slots__ = ("_buffer", "_view", "_row_count", "_dimension", "_row_bytes")

    def __init__(self, buffer: bytes | memoryview, *, row_count: int, dimension: int) -> None:
        if type(row_count) is not int or row_count < 0 or type(dimension) is not int or dimension <= 0:
            raise ValueError("VIDEO_VECTOR_SEQUENCE_GEOMETRY_INVALID")
        row_bytes = dimension * 4
        expected_bytes = row_count * row_bytes
        raw_view = memoryview(buffer)
        if raw_view.ndim != 1 or raw_view.format != "B":
            raw_view = raw_view.cast("B")
        if len(raw_view) != expected_bytes:
            raise ValueError("VIDEO_VECTOR_SEQUENCE_LENGTH_INVALID")
        self._buffer = buffer
        self._view = raw_view.toreadonly()
        self._row_count = row_count
        self._dimension = dimension
        self._row_bytes = row_bytes

    @property
    def dimension(self) -> int:
        return self._dimension

    def __len__(self) -> int:
        return self._row_count

    def __getitem__(self, index: int | slice) -> memoryview | tuple[memoryview, ...]:
        if isinstance(index, slice):
            start, stop, step = index.indices(self._row_count)
            return tuple(self[i] for i in range(start, stop, step))
        if not isinstance(index, int):
            raise TypeError("ReadOnlyVectorSequence indices must be integers or slices")
        if index < 0:
            index += self._row_count
        if index < 0 or index >= self._row_count:
            raise IndexError("ReadOnlyVectorSequence index out of range")
        offset = index * self._row_bytes
        return self._view[offset:offset + self._row_bytes]

    def as_float32_matrix(self) -> np.ndarray:
        """Return a zero-copy read-only (row_count, dimension) <f4 view."""
        if self._row_count == 0:
            empty = np.empty((0, self._dimension), dtype="<f4")
            empty.flags.writeable = False
            return empty
        matrix = np.frombuffer(
            self._view, dtype="<f4", count=self._row_count * self._dimension,
        ).reshape(self._row_count, self._dimension)
        matrix.flags.writeable = False
        return matrix

    def __eq__(self, other: object) -> bool:
        if isinstance(other, ReadOnlyVectorSequence):
            return (
                self._row_count == other._row_count
                and self._dimension == other._dimension
                and self._view == other._view
            )
        if isinstance(other, tuple):
            return len(other) == self._row_count and all(
                self[i] == other[i] for i in range(self._row_count)
            )
        return NotImplemented


def _read_only_vector_sequence_from_fd(
    vectors_fd: int,
    *,
    row_count: int,
    dimension: int,
    expected_bytes: int,
) -> ReadOnlyVectorSequence:
    """Capture the verified vector file into one contiguous read-only sequence view."""
    if expected_bytes != row_count * dimension * 4:
        raise ValueError("VIDEO_SEALED_VECTOR_LENGTH_MISMATCH")
    if expected_bytes == 0:
        return ReadOnlyVectorSequence(b"", row_count=0, dimension=dimension)
    os.lseek(vectors_fd, 0, os.SEEK_SET)
    raw = bytearray(expected_bytes)
    mv = memoryview(raw)
    offset = 0
    while offset < expected_bytes:
        chunk = os.read(vectors_fd, min(STREAM_HASH_CHUNK_BYTES, expected_bytes - offset))
        if not chunk:
            raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
        end = offset + len(chunk)
        mv[offset:end] = chunk
        offset = end
    if os.read(vectors_fd, 1):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    mv.release()
    return ReadOnlyVectorSequence(bytes(raw), row_count=row_count, dimension=dimension)


@dataclass
class _CapturedAdmittedVideoArtifacts:
    small_payloads: dict[str, bytes]
    digests: dict[str, str]
    sizes: dict[str, int]
    signatures: dict[str, tuple[int, int, int, int, int]]
    database_fd: int
    vectors_fd: int
    _closed: bool = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        first_error: BaseException | None = None
        for fd in (self.database_fd, self.vectors_fd):
            try:
                os.close(fd)
            except BaseException as exc:
                if first_error is None:
                    first_error = exc
        if first_error is not None:
            raise first_error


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
    vectors: Sequence[bytes | memoryview]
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
        "generation_id": snapshot.generation_id, "revision_id": snapshot.revision_id,
        "video_space_id": snapshot.video_space_id, "runtime_identity": snapshot.runtime_identity,
        "space": _detached_json_value(snapshot.space), "policy": _detached_json_value(snapshot.policy),
        "generation": _detached_json_value(snapshot.generation),
        "seal": _detached_json_value(snapshot.seal),
        "declared_inventory": _detached_json_value(snapshot.declared_inventory),
        "expected_coverage": _detached_json_value(snapshot.expected_coverage),
        "artifact_commitments": dict(snapshot.artifact_commitments),
        "records": [{"vector_row_id": row.vector_row_id, "expected_ordinal": row.expected_ordinal,
                     "metadata": _detached_json_value(row.metadata),
                     "occurrence_bindings": [vars(item) for item in row.occurrence_bindings],
                     "processor_receipt": _detached_json_value(row.processor_receipt)}
                    for row in snapshot.records],
        "vectors": [hashlib.sha256(value).hexdigest() for value in snapshot.vectors],
    }
    return hashlib.sha256(b"VIP07:AUTHENTICATED-VIDEO-SNAPSHOT:v1\x00" + canonical_json_bytes(projection)).hexdigest()


def _freeze_json_value(value: object) -> object:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_json_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json_value(item) for item in value)
    return value


def _file_signature(path: Path) -> tuple[int, int, int, int, int]:
    info = path.stat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _capture_admitted_video_payloads(
    paths: VideoRevisionPaths,
) -> _CapturedAdmittedVideoArtifacts:
    named_paths = {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }
    if any(not named_paths[key].is_file() for key in ("manifest", "database", "vectors")):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if any(not named_paths[key].is_file() for key in ("seal", "admission")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    initial = {key: _file_signature(path) for key, path in named_paths.items()}
    if sum(initial[key][2] for key in _BOUNDED_METADATA_ARTIFACT_KEYS) > MAX_ADMITTED_VIDEO_METADATA_BYTES:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    small_payloads: dict[str, bytes] = {}
    digests: dict[str, str] = {}
    sizes: dict[str, int] = {}
    signatures: dict[str, tuple[int, int, int, int, int]] = {}
    captured_metadata_bytes = 0
    database_fd: int | None = None
    vectors_fd: int | None = None
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    try:
        for key, path in named_paths.items():
            fd = os.open(path, os.O_RDONLY | nofollow)
            keep_fd = key in ("database", "vectors")
            try:
                before = os.fstat(fd)
                before_signature = (
                    before.st_dev, before.st_ino, before.st_size,
                    before.st_mtime_ns, before.st_ctime_ns,
                )
                if not stat.S_ISREG(before.st_mode) or before_signature != initial[key]:
                    raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
                hasher = hashlib.sha256()
                total_read = 0
                if key in _BOUNDED_METADATA_ARTIFACT_KEYS:
                    remaining_limit = MAX_ADMITTED_VIDEO_METADATA_BYTES - captured_metadata_bytes
                    if before.st_size > remaining_limit:
                        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
                    chunks: list[bytes] = []
                    remaining = remaining_limit + 1
                    while remaining:
                        chunk = os.read(fd, min(STREAM_HASH_CHUNK_BYTES, remaining))
                        if not chunk:
                            break
                        hasher.update(chunk)
                        chunks.append(chunk)
                        total_read += len(chunk)
                        remaining -= len(chunk)
                    raw = b"".join(chunks)
                    if len(raw) > remaining_limit:
                        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
                else:
                    while True:
                        chunk = os.read(fd, STREAM_HASH_CHUNK_BYTES)
                        if not chunk:
                            break
                        hasher.update(chunk)
                        total_read += len(chunk)
                    raw = None
                after = os.fstat(fd)
                after_signature = (
                    after.st_dev, after.st_ino, after.st_size,
                    after.st_mtime_ns, after.st_ctime_ns,
                )
                if (total_read != before.st_size or before_signature != after_signature
                        or _file_signature(path) != before_signature):
                    raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
                if raw is not None:
                    small_payloads[key] = raw
                    captured_metadata_bytes += len(raw)
                digests[key] = hasher.hexdigest()
                sizes[key] = total_read
                signatures[key] = before_signature
            except BaseException:
                os.close(fd)
                raise
            if keep_fd:
                if key == "database":
                    database_fd = fd
                else:
                    vectors_fd = fd
            else:
                os.close(fd)
    except BaseException:
        if database_fd is not None:
            os.close(database_fd)
        if vectors_fd is not None:
            os.close(vectors_fd)
        raise
    if sum(map(len, small_payloads.values())) > MAX_ADMITTED_VIDEO_METADATA_BYTES:
        if database_fd is not None:
            os.close(database_fd)
        if vectors_fd is not None:
            os.close(vectors_fd)
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    if database_fd is None or vectors_fd is None:
        if database_fd is not None:
            os.close(database_fd)
        if vectors_fd is not None:
            os.close(vectors_fd)
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    return _CapturedAdmittedVideoArtifacts(
        small_payloads=small_payloads,
        digests=digests,
        sizes=sizes,
        signatures=signatures,
        database_fd=database_fd,
        vectors_fd=vectors_fd,
    )


def _ensure_admitted_payloads_unchanged(
    paths: VideoRevisionPaths,
    signatures: Mapping[str, tuple[int, int, int, int, int]],
) -> None:
    named_paths = {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }
    if any(_file_signature(named_paths[key]) != signature for key, signature in signatures.items()):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def read_provisional_real_eg2_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: AdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Isolated qualification-only reader for provisional REAL_EG2 snapshots."""
    if not getattr(expected_trust, "provisional_qualification", False) or getattr(expected_trust, "expected_qualification_mode", "") != "REAL_EG2":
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
    return _read_verified_video_revision_snapshot(paths, expected_trust, allow_provisional=False, allow_pilot=True)


def read_actual_pilot_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: ActualPilotAdmissionTrustExpectation,
) -> AdmittedVideoRevisionSnapshot:
    """Read actual-pilot output only after current operational authority revalidation."""
    if type(expected_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False, allow_actual_pilot=True
    )


def read_personal_local_video_revision(
    paths: VideoRevisionPaths,
    expected_trust: object,
) -> AdmittedVideoRevisionSnapshot:
    """Read the pinned RC01 generation using local integrity anchors only.

    This dedicated entry point preserves the historic admission receipt and
    verifies its digest chain without revalidating the pilot's current grant.
    """
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    if type(expected_trust) is not PersonalLocalAdmissionTrustExpectation:
        raise ValueError("PERSONAL_LOCAL_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    return _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False,
    )


def read_admitted_ordinary_v2_video_revision(
    paths: VideoRevisionPaths,
    *, commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    now_utc: object,
) -> tuple[AdmittedVideoRevisionSnapshot, VerifiedOrdinaryV2AdmissionCapability]:
    """Reverify independent proofs and return the authenticated V2 snapshot with its capability."""
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1, OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence, VerifiedSourceRights,
        require_ordinary_v2_commitment_matches_proofs, verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    if (type(commitment) is not OrdinaryV2AdmissionCommitmentV1
            or type(source_rights) is not VerifiedSourceRights
            or type(output_evidence) is not VerifiedOrdinaryV2OutputEvidence):
        raise OrdinaryV2AdmissionDenied("ordinary V2 reader requires verifier-issued proof inputs")
    rights = verify_ordinary_v2_source_rights(
        source_rights.envelope_bytes, expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=source_rights_expected_scope, trust=source_rights_trust, now_utc=now_utc,
    )
    output = verify_ordinary_v2_output_attestation(
        output_evidence.envelope_bytes, expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=output_expected_scope, trust=output_trust, now_utc=now_utc,
    )
    if rights.test_only or output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot authorize ordinary V2 snapshot reading")
    require_ordinary_v2_commitment_matches_proofs(commitment, rights, output)
    index_root = paths.root.parents[2]
    try:
        canonical_index_root = index_root.resolve(strict=True)
    except OSError as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
    if str(index_root) != str(canonical_index_root) or str(canonical_index_root) != commitment.index_root_id:
        raise OrdinaryV2AdmissionDenied("ordinary V2 commitment does not bind the canonical index root")
    expected_trust = AdmissionTrustExpectation(
        commitment.generation_id, commitment.revision_id, commitment.admission_receipt_sha256,
        provisional_qualification=False, expected_qualification_mode="REAL_EG2",
    )
    snapshot = _read_verified_video_revision_snapshot(
        paths, expected_trust, allow_provisional=False, allow_ordinary_v2=True,
    )
    receipt_bytes = paths.admission_receipt.read_bytes()
    if hashlib.sha256(receipt_bytes).hexdigest() != snapshot.artifact_commitments.get("admission"):
        raise OrdinaryV2AdmissionDenied("ordinary V2 receipt changed after snapshot authentication")
    receipt = parse_canonical_json(receipt_bytes)
    for field_name, expected_value in commitment.to_dict().items():
        if field_name == "admission_receipt_sha256":
            continue
        if receipt.get(field_name) != expected_value:
            raise OrdinaryV2AdmissionDenied("ordinary V2 receipt differs from independent commitment")
    try:
        from persistent_local_index.storage import WriterLock

        with WriterLock.existing_shared(paths.lock):
            _verify_persisted_ordinary_build_evidence(
                paths, output.payload.scope, receipt["artifact_inventory"], paths.seal_receipt.read_bytes(), rights,
            )
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 BUILD completion evidence changed after admission") from exc
    from vip_fvs.ordinary_v2_admission import issue_ordinary_v2_admission_capability
    capability = issue_ordinary_v2_admission_capability(
        snapshot, commitment=commitment, source_rights=rights, output_evidence=output,
    )
    return snapshot, capability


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
        captured = _capture_admitted_video_payloads(paths)
        try:
            _verify_admitted_video_revision_snapshot(
                paths, expected_trust, captured=captured,
                allow_provisional=allow_provisional, allow_pilot=allow_pilot,
                allow_actual_pilot=allow_actual_pilot, allow_ordinary_v2=allow_ordinary_v2,
            )
            identity = _identity_from_persisted(
                paths, expected_trust.video_generation_id, expected_trust.video_revision_id,
                manifest_payload=captured.small_payloads["manifest"],
                database_fd=captured.database_fd,
            )
            db = _open_video_database_snapshot(captured.database_fd)
            try:
                expected_ordinals = {
                    item["window_fingerprint"]: item["expected_ordinal"]
                    for item in identity.expected_coverage
                }
                bindings_by_row: dict[int, list[VideoWindowOccurrence]] = {}
                for binding in db.execute(
                    "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                    "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
                ):
                    bindings_by_row.setdefault(binding["vector_row_id"], []).append(
                        VideoWindowOccurrence(
                            binding["occurrence_id"],
                            binding["source_revision_id"],
                            binding["authorization_ref"],
                            binding["temporal_binding_sha256"],
                        )
                    )
                records: list[AdmittedVideoWindowRecord] = []
                dimension = identity.space["dimension"]
                for row in db.execute(
                    "SELECT w.vector_row_id,w.window_fingerprint,w.metadata_json,r.canonical_json "
                    "FROM video_windows w JOIN video_processor_receipts r USING(vector_row_id) "
                    "ORDER BY w.vector_row_id"
                ):
                    row_id = row["vector_row_id"]
                    metadata = parse_canonical_json(bytes(row["metadata_json"]))
                    bindings = tuple(bindings_by_row.get(row_id, ()))
                    record = AdmittedVideoWindowRecord(
                        vector_row_id=row_id,
                        expected_ordinal=expected_ordinals[row["window_fingerprint"]],
                        metadata=_freeze_json_value(metadata),
                        occurrence_bindings=bindings,
                        processor_receipt=_freeze_json_value(parse_canonical_json(bytes(row["canonical_json"]))),
                    )
                    records.append(record)
            finally:
                db.close()
            vectors = _read_only_vector_sequence_from_fd(
                captured.vectors_fd,
                row_count=len(records),
                dimension=dimension,
                expected_bytes=captured.sizes["vectors"],
            )
            _ensure_admitted_payloads_unchanged(paths, captured.signatures)
            snapshot = AdmittedVideoRevisionSnapshot(
                generation_id=identity.video_generation_id,
                revision_id=identity.video_revision_id,
                video_space_id=identity.video_space_id,
                runtime_identity=identity.runtime_identity,
                space=_freeze_json_value(dict(identity.space)),
                policy=_freeze_json_value(dict(identity.policy)),
                records=tuple(records),
                vectors=vectors,
                declared_inventory=tuple(_freeze_json_value(dict(item)) for item in identity.declared_inventory),
                expected_coverage=tuple(_freeze_json_value(dict(item)) for item in identity.expected_coverage),
                generation=_freeze_json_value(dict(identity.generation)),
                seal=_freeze_json_value(parse_canonical_json(captured.small_payloads["seal"])),
                artifact_commitments=MappingProxyType({
                    key: captured.digests[key]
                    for key in ("manifest", "database", "vectors", "seal", "admission")
                }),
                _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
            )
            return replace(snapshot, authentication_sha256=_authenticated_snapshot_digest(snapshot))
        finally:
            captured.close()

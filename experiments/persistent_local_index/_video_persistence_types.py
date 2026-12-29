"""Immutable data models, path helpers, and receipt digest helpers for video persistence."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from ._video_persistence_constants import (
    _VIDEO_TEMPORAL_BINDING_DOMAIN,
    _VIDEO_ADMISSION_RECEIPT_DOMAIN,
    _PILOT_ADMISSION_RECEIPT_DOMAIN,
    _ACTUAL_PILOT_ADMISSION_RECEIPT_DOMAIN,
    _EXECUTION_OUTPUT_EVIDENCE_DOMAIN,
    _AUTHENTICATED_SNAPSHOT_DOMAIN,
    _I64_MIN,
    _I64_MAX,
    _EXPECTED_FIELDS,
    _TEMPORAL_BINDING_INPUT_FIELDS,
    _SYNTHETIC_FIXTURE_SPACE,
    _SYNTHETIC_FIXTURE_POLICY,
    _is_nonempty_str,
    _is_sha256_str,
    canonical_json_bytes,
    _detached_json_value,
    _domain_sha,
    _require_uuid4_string,
    _require_digest,
    _require_i64,
    _exact_object,
)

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


def _ordinary_build_reservation_locators(root: Path, reservation_id: object) -> tuple[Path, Path]:
    """Validate the persisted identifier before deriving reservation paths."""
    checked_id = _require_digest(reservation_id, "ORDINARY_BUILD_RESERVATION_ID")
    return root / f"{checked_id}.json", root / f"{checked_id}.constructor-claim.json"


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

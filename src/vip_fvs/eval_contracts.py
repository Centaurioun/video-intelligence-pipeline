"""Canonical NT5-P6 evaluation contracts (Ruling 074, P6-T1)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Sequence, Union

from gate0.identity import opaque_id, validate_digest
from vip_fvs.visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)

MOVEMENT_INSTANCE_IDENTITY_SCHEMA_VERSION = "vip.eval.movement_instance.v1"


def _require_nonempty_str(value: object, name: str) -> str:
    if type(value) is not str or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _require_sha256_hex(value: object, name: str) -> str:
    if type(value) is not str or not validate_digest(value):
        raise ValueError(f"{name} must be a valid 64-char hex sha256 digest")
    return value


def _require_nonneg_int(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer (bool rejected)")
    return value


def _require_bool(value: object, name: str) -> bool:
    if type(value) is not bool:
        raise TypeError(f"{name} must be a strict bool")
    return value


@dataclass(frozen=True)
class MovementInstanceUnit:
    """Immutable, representation-independent annotated movement interval."""

    source_id: str
    source_sha256: str
    source_revision_id: str
    occurrence_id: str
    stream_index: int
    timebase: RationalTimebase
    start_pts: int
    end_pts_exclusive: int
    coordinate_domain: str
    annotation_manifest_version: str
    annotation_manifest_digest: str
    identity_schema_version: str = MOVEMENT_INSTANCE_IDENTITY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _require_nonempty_str(self.source_id, "source_id")
        _require_sha256_hex(self.source_sha256, "source_sha256")
        _require_nonempty_str(self.source_revision_id, "source_revision_id")
        _require_nonempty_str(self.occurrence_id, "occurrence_id")
        _require_nonneg_int(self.stream_index, "stream_index")
        if not isinstance(self.timebase, RationalTimebase):
            raise ValueError("timebase must be RationalTimebase")
        start = _require_nonneg_int(self.start_pts, "start_pts")
        end = _require_nonneg_int(self.end_pts_exclusive, "end_pts_exclusive")
        if end <= start:
            raise ValueError("end_pts_exclusive must be strictly greater than start_pts")
        _require_nonempty_str(self.coordinate_domain, "coordinate_domain")
        _require_nonempty_str(self.annotation_manifest_version, "annotation_manifest_version")
        _require_sha256_hex(self.annotation_manifest_digest, "annotation_manifest_digest")
        _require_nonempty_str(self.identity_schema_version, "identity_schema_version")

    @property
    def movement_instance_id(self) -> str:
        """Deterministic opaque ID independent of annotation manifest version/digest."""
        seed = {
            "schema": self.identity_schema_version,
            "source_id": self.source_id,
            "source_sha256": self.source_sha256,
            "source_revision_id": self.source_revision_id,
            "occurrence_id": self.occurrence_id,
            "stream_index": self.stream_index,
            "timebase_num": self.timebase.num,
            "timebase_den": self.timebase.den,
            "start_pts": self.start_pts,
            "end_pts_exclusive": self.end_pts_exclusive,
            "coordinate_domain": self.coordinate_domain,
        }
        return opaque_id("mov", seed)

    def start_seconds(self) -> Fraction:
        return Fraction(self.start_pts * self.timebase.num, self.timebase.den)

    def end_seconds(self) -> Fraction:
        return Fraction(self.end_pts_exclusive * self.timebase.num, self.timebase.den)


@dataclass(frozen=True)
class VerifiedSourceOccurrenceBinding:
    """Explicit verified source/occurrence binding for candidate-to-instance mapping."""

    source_id: str
    source_sha256: str
    source_revision_id: str
    occurrence_id: str

    def __post_init__(self) -> None:
        _require_nonempty_str(self.source_id, "source_id")
        _require_sha256_hex(self.source_sha256, "source_sha256")
        _require_nonempty_str(self.source_revision_id, "source_revision_id")
        _require_nonempty_str(self.occurrence_id, "occurrence_id")


class MappingOutcome(str, Enum):
    UNIQUE_MAPPED = "UNIQUE_MAPPED"
    UNMAPPED = "UNMAPPED"
    AMBIGUOUS = "AMBIGUOUS"
    INVALID_OR_INCOMPATIBLE = "INVALID_OR_INCOMPATIBLE"


@dataclass(frozen=True)
class CandidateMappingResult:
    outcome: MappingOutcome
    matched_instance_ids: tuple[str, ...]


def map_candidate_to_movement_instances(
    candidate: Union[PointCandidateIdentity, VideoWindowCandidateIdentity],
    manifest_units: Sequence[MovementInstanceUnit],
    *,
    binding: VerifiedSourceOccurrenceBinding,
    frozen_iou_threshold: Fraction,
) -> CandidateMappingResult:
    """Deterministically map a canonical POINT or VIDEO_WINDOW candidate to MovementInstanceUnits."""
    if not isinstance(binding, VerifiedSourceOccurrenceBinding):
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    if not isinstance(frozen_iou_threshold, Fraction) or frozen_iou_threshold <= 0 or frozen_iou_threshold > 1:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())

    if isinstance(candidate, PointCandidateIdentity):
        if (
            candidate.source_sha256 != binding.source_sha256
            or candidate.source_revision_id != binding.source_revision_id
            or candidate.occurrence_id != binding.occurrence_id
        ):
            return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
        sample_sec = Fraction(candidate.source_sample_pts * candidate.timebase.num, candidate.timebase.den)
        matched = tuple(
            u.movement_instance_id
            for u in manifest_units
            if (
                u.source_id == binding.source_id
                and u.source_sha256 == binding.source_sha256
                and u.source_revision_id == binding.source_revision_id
                and u.occurrence_id == binding.occurrence_id
                and u.stream_index == candidate.selected_stream_index
                and u.coordinate_domain == candidate.coordinate_domain
                and u.start_seconds() <= sample_sec < u.end_seconds()
            )
        )
    elif isinstance(candidate, VideoWindowCandidateIdentity):
        if (
            candidate.source_sha256 != binding.source_sha256
            or candidate.occurrence_id != binding.occurrence_id
        ):
            return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
        cand_start = Fraction(candidate.start_pts * candidate.timebase.num, candidate.timebase.den)
        cand_end = Fraction(candidate.end_pts_exclusive * candidate.timebase.num, candidate.timebase.den)
        matched_list: list[str] = []
        for u in manifest_units:
            if not (
                u.source_id == binding.source_id
                and u.source_sha256 == binding.source_sha256
                and u.source_revision_id == binding.source_revision_id
                and u.occurrence_id == binding.occurrence_id
                and u.stream_index == candidate.selected_stream_index
                and u.coordinate_domain == candidate.coordinate_domain
            ):
                continue
            u_start = u.start_seconds()
            u_end = u.end_seconds()
            inter = min(cand_end, u_end) - max(cand_start, u_start)
            if inter <= 0:
                continue
            union = max(cand_end, u_end) - min(cand_start, u_start)
            if union > 0 and (inter / union) >= frozen_iou_threshold:
                matched_list.append(u.movement_instance_id)
        matched = tuple(matched_list)
    else:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())

    if len(matched) == 0:
        return CandidateMappingResult(MappingOutcome.UNMAPPED, ())
    if len(matched) == 1:
        return CandidateMappingResult(MappingOutcome.UNIQUE_MAPPED, matched)
    return CandidateMappingResult(MappingOutcome.AMBIGUOUS, matched)


@dataclass(frozen=True)
class EvalAssetRecord:
    """Immutable evaluation asset record preserving distinct lineage axes."""

    asset_id: str
    source_id: str
    source_revision_id: str
    occurrence_id: str | None
    event_id: str | None
    session_id: str | None
    performer_group_id: str | None
    group_id: str | None
    derived_from_asset_id: str | None
    dup_cluster_id: str | None
    exact_dup_sha256: str


@dataclass(frozen=True)
class EvalRightsRecord:
    """Immutable evaluation rights record with strict boolean authorization flags."""

    asset_id: str
    eval_eligible: bool
    catalogue_eligible: bool
    training_eligible: bool
    third_party_processing_eligible: bool
    minors_excluded: bool
    license_or_grant_ref: str
    derived_artifact_cleared: bool
    pii_redacted: bool
    retention_policy_ref: str

    def __post_init__(self) -> None:
        _require_nonempty_str(self.asset_id, "asset_id")
        _require_bool(self.eval_eligible, "eval_eligible")
        _require_bool(self.catalogue_eligible, "catalogue_eligible")
        _require_bool(self.training_eligible, "training_eligible")
        _require_bool(self.third_party_processing_eligible, "third_party_processing_eligible")
        _require_bool(self.minors_excluded, "minors_excluded")
        _require_nonempty_str(self.license_or_grant_ref, "license_or_grant_ref")
        _require_bool(self.derived_artifact_cleared, "derived_artifact_cleared")
        _require_bool(self.pii_redacted, "pii_redacted")
        _require_nonempty_str(self.retention_policy_ref, "retention_policy_ref")

    def is_eval_admissible(self) -> bool:
        return self.eval_eligible and self.minors_excluded and self.derived_artifact_cleared


class RelevanceLabel(str, Enum):
    STRICT = "STRICT"
    BROAD_ONLY = "BROAD_ONLY"
    IRRELEVANT = "IRRELEVANT"
    UNKNOWN = "UNKNOWN"


class JudgmentTrack(str, Enum):
    TRACK_E_EXPLORATORY = "TRACK_E_EXPLORATORY"
    TRACK_C_HUMAN_GOLD = "TRACK_C_HUMAN_GOLD"


class ObservationStatus(str, Enum):
    OBSERVED = "OBSERVED"
    NOT_OBSERVED = "NOT_OBSERVED"


class EvaluationDomain(str, Enum):
    SYNTHETIC_CONTRACT_VERIFICATION = "SYNTHETIC_CONTRACT_VERIFICATION"
    REAL_EVALUATION_AUTHORIZED = "REAL_EVALUATION_AUTHORIZED"


@dataclass(frozen=True)
class MetricValue:
    status: ObservationStatus
    value: float | None = None


@dataclass(frozen=True)
class EvalJudgmentRecord:
    query_id: str
    movement_instance_id: str
    track: JudgmentTrack
    relevance: RelevanceLabel
    annotation_version: str
    provenance_ref: str
    manifest_id: str
    evaluation_domain: EvaluationDomain

    def establishes_real_human_gold(self) -> bool:
        return (
            self.track == JudgmentTrack.TRACK_C_HUMAN_GOLD
            and self.evaluation_domain == EvaluationDomain.REAL_EVALUATION_AUTHORIZED
        )

"""Canonical NT5-P6 evaluation contracts (Ruling 074 + Ruling 075 closure)."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from fractions import Fraction
import math
from typing import Union

from gate0.identity import digest_json, opaque_id, validate_digest
from vip_fvs.visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)

MOVEMENT_INSTANCE_IDENTITY_SCHEMA_VERSION = "vip.eval.movement_instance.v1"
MOVEMENT_ANNOTATION_MANIFEST_SCHEMA_VERSION = "vip.eval.movement_annotation_manifest.v2"
MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION = "vip.eval.movement_annotation_manifest.v3"
JUDGMENT_RECORD_SCHEMA_VERSION = "vip.eval.judgment_record.v1"
JUDGMENT_RECORD_V2_SCHEMA_VERSION = "vip.eval.judgment_record.v2"
JUDGMENT_MANIFEST_SCHEMA_VERSION = "vip.eval.judgment_manifest.v1"
FROZEN_JUDGMENT_POOL_SCHEMA_VERSION = "vip.eval.frozen_judgment_pool.v1"
COORDINATE_ORIGIN_AUTHORITY_SCHEMA_VERSION = "vip.eval.coordinate_origin_authority.v2"
_VERIFIED_AUTHORITY_TOKEN = object()


@dataclass(frozen=True)
class CoordinateOriginAuthority:
    """Independently committed authority for one source-occurrence coordinate origin."""

    source_id: str
    source_sha256: str
    source_revision_id: str
    occurrence_id: str
    selected_stream_index: int
    timebase: RationalTimebase
    coordinate_domain: str
    coordinate_origin: str
    evidence_ref: str
    schema_version: str = COORDINATE_ORIGIN_AUTHORITY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        for name in ("source_id", "source_revision_id", "occurrence_id", "coordinate_domain", "coordinate_origin", "evidence_ref", "schema_version"):
            _require_nonempty_str(getattr(self, name), name)
        _require_sha256_hex(self.source_sha256, "source_sha256")
        _require_nonneg_int(self.selected_stream_index, "selected_stream_index")
        if not isinstance(self.timebase, RationalTimebase):
            raise TypeError("timebase must be RationalTimebase")
        if self.schema_version != COORDINATE_ORIGIN_AUTHORITY_SCHEMA_VERSION:
            raise ValueError("unsupported coordinate origin authority schema")

    @property
    def commitment(self) -> str:
        return digest_json({"schema_version": self.schema_version, "source_id": self.source_id,
            "source_sha256": self.source_sha256, "source_revision_id": self.source_revision_id,
            "occurrence_id": self.occurrence_id, "selected_stream_index": self.selected_stream_index,
            "timebase_num": self.timebase.num, "timebase_den": self.timebase.den,
            "coordinate_domain": self.coordinate_domain, "coordinate_origin": self.coordinate_origin,
            "evidence_ref": self.evidence_ref})


@dataclass(frozen=True)
class JudgmentManifest:
    """Immutable judgment content authority; its expected digest is supplied externally."""

    evaluation_id: str
    track: "JudgmentTrack"
    annotation_identity: str
    manifest_id: str
    ordered_query_ids: tuple[str, ...]
    judgments: tuple["EvalJudgmentRecordV2", ...]
    frozen_pool_commitment: str
    schema_version: str = JUDGMENT_MANIFEST_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _require_nonempty_str(self.evaluation_id, "evaluation_id")
        _require_nonempty_str(self.annotation_identity, "annotation_identity")
        _require_nonempty_str(self.manifest_id, "manifest_id")
        if not isinstance(self.track, JudgmentTrack):
            raise TypeError("track must be JudgmentTrack")
        if type(self.ordered_query_ids) is not tuple or any(type(q) is not str or not q for q in self.ordered_query_ids):
            raise ValueError("ordered_query_ids must be a tuple of non-empty strings")
        if len(set(self.ordered_query_ids)) != len(self.ordered_query_ids):
            raise ValueError("ordered_query_ids must be unique")
        if type(self.judgments) is not tuple or any(not isinstance(j, EvalJudgmentRecordV2) for j in self.judgments):
            raise ValueError("judgments must contain only EvalJudgmentRecordV2 records")
        _require_sha256_hex(self.frozen_pool_commitment, "frozen_pool_commitment")
        if self.schema_version != JUDGMENT_MANIFEST_SCHEMA_VERSION:
            raise ValueError("unsupported judgment manifest schema")

    def projection(self) -> dict[str, object]:
        return {"schema_version": self.schema_version, "evaluation_id": self.evaluation_id,
            "track": self.track.value, "annotation_identity": self.annotation_identity,
            "manifest_id": self.manifest_id,
            "ordered_query_ids": list(self.ordered_query_ids),
            "judgments": [j.judgment_digest for j in self.judgments],
            "frozen_pool_commitment": self.frozen_pool_commitment}

    @property
    def commitment(self) -> str:
        return digest_json(self.projection())


@dataclass(frozen=True)
class FrozenJudgmentPool:
    """Separately scoped, precommitted pool membership authority."""

    evaluation_id: str
    track: "JudgmentTrack"
    query_id: str
    annotation_version: str
    gallery_universe_id: str
    eligible_movement_instance_ids: tuple[str, ...]
    membership_policy: str
    schema_version: str = FROZEN_JUDGMENT_POOL_SCHEMA_VERSION

    def __post_init__(self) -> None:
        for name in ("evaluation_id", "query_id", "annotation_version", "gallery_universe_id", "membership_policy", "schema_version"):
            _require_nonempty_str(getattr(self, name), name)
        if not isinstance(self.track, JudgmentTrack):
            raise TypeError("track must be JudgmentTrack")
        if type(self.eligible_movement_instance_ids) is not tuple or any(type(x) is not str or not x for x in self.eligible_movement_instance_ids):
            raise ValueError("eligible_movement_instance_ids must be a tuple of non-empty strings")
        if tuple(sorted(set(self.eligible_movement_instance_ids))) != self.eligible_movement_instance_ids:
            raise ValueError("pool membership must be sorted and unique")
        if self.schema_version != FROZEN_JUDGMENT_POOL_SCHEMA_VERSION:
            raise ValueError("unsupported frozen judgment pool schema")

    def projection(self) -> dict[str, object]:
        return {"schema_version": self.schema_version, "evaluation_id": self.evaluation_id,
            "track": self.track.value, "query_id": self.query_id,
            "annotation_version": self.annotation_version, "gallery_universe_id": self.gallery_universe_id,
            "eligible_movement_instance_ids": list(self.eligible_movement_instance_ids),
            "membership_policy": self.membership_policy}

    @property
    def commitment(self) -> str:
        return digest_json(self.projection())


@dataclass(frozen=True)
class VerifiedJudgmentAuthorities:
    schema_version: str
    manifest: JudgmentManifest
    pool: FrozenJudgmentPool
    records: tuple["EvalJudgmentRecordV2", ...]
    manifest_commitment: str
    pool_commitment: str
    _verification_token: object = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._verification_token is not _VERIFIED_AUTHORITY_TOKEN:
            raise ValueError("verified judgment authorities must come from the verifier")


def verify_judgment_authorities(records: tuple["EvalJudgmentRecordV2", ...], manifest: JudgmentManifest,
        pool: FrozenJudgmentPool, *, expected_manifest_commitment: str,
        expected_pool_commitment: str) -> VerifiedJudgmentAuthorities | None:
    """Build trusted authority only after independent content, membership and scope checks."""
    if not isinstance(manifest, JudgmentManifest) or not isinstance(pool, FrozenJudgmentPool):
        return None
    if type(records) is not tuple or any(not isinstance(j, EvalJudgmentRecordV2) for j in records):
        return None
    if records != manifest.judgments:
        return None
    if manifest.commitment != expected_manifest_commitment or pool.commitment != expected_pool_commitment:
        return None
    if manifest.frozen_pool_commitment != expected_pool_commitment:
        return None
    if (manifest.evaluation_id != pool.evaluation_id or manifest.track != pool.track
            or manifest.annotation_identity != pool.annotation_version
            or pool.query_id not in manifest.ordered_query_ids):
        return None
    members = set(pool.eligible_movement_instance_ids)
    if any(j.query_id != pool.query_id or j.track != manifest.track
           or j.annotation_version != manifest.annotation_identity or j.manifest_id != manifest.manifest_id
           or j.movement_instance_id not in members for j in records):
        return None
    return VerifiedJudgmentAuthorities("vip.eval.verified_judgment_authorities.v1", manifest,
        pool, records, manifest.commitment, pool.commitment, _VERIFIED_AUTHORITY_TOKEN)


def _require_nonempty_str(value: object, name: str) -> str:
    if type(value) is not str or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _require_optional_nonempty_str(value: object, name: str) -> str | None:
    if value is None:
        return None
    if type(value) is not str or not value.strip():
        raise TypeError(f"{name} must be None or a non-empty string")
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
    coordinate_origin: str = "SYNTHETIC_ORIGIN_0"
    identity_schema_version: str = MOVEMENT_INSTANCE_IDENTITY_SCHEMA_VERSION
    origin_authority_commitment: str | None = None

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
        _require_nonempty_str(self.coordinate_origin, "coordinate_origin")
        _require_nonempty_str(self.annotation_manifest_version, "annotation_manifest_version")
        _require_sha256_hex(self.annotation_manifest_digest, "annotation_manifest_digest")
        _require_nonempty_str(self.identity_schema_version, "identity_schema_version")
        if self.origin_authority_commitment is not None:
            _require_sha256_hex(self.origin_authority_commitment, "origin_authority_commitment")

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
            **({"coordinate_origin": self.coordinate_origin,
               "origin_authority_commitment": self.origin_authority_commitment}
               if self.identity_schema_version.endswith(".v2") else {}),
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
    coordinate_origin: str = "SYNTHETIC_ORIGIN_0"
    origin_authority_commitment: str | None = None
    selected_stream_index: int | None = None
    timebase: RationalTimebase | None = None

    def __post_init__(self) -> None:
        _require_nonempty_str(self.source_id, "source_id")
        _require_sha256_hex(self.source_sha256, "source_sha256")
        _require_nonempty_str(self.source_revision_id, "source_revision_id")
        _require_nonempty_str(self.occurrence_id, "occurrence_id")
        _require_nonempty_str(self.coordinate_origin, "coordinate_origin")
        if self.origin_authority_commitment is not None:
            _require_sha256_hex(self.origin_authority_commitment, "origin_authority_commitment")
        if self.selected_stream_index is not None:
            _require_nonneg_int(self.selected_stream_index, "selected_stream_index")
        if self.timebase is not None and not isinstance(self.timebase, RationalTimebase):
            raise TypeError("timebase must be RationalTimebase or None")


@dataclass(frozen=True)
class MovementAnnotationManifest:
    """Immutable, canonically digested movement annotation manifest (F75-02)."""

    annotation_manifest_version: str
    coordinate_domain: str
    frozen_iou_threshold: Fraction
    movement_units: tuple[MovementInstanceUnit, ...]
    source_bindings: tuple[VerifiedSourceOccurrenceBinding, ...]
    schema_version: str = MOVEMENT_ANNOTATION_MANIFEST_SCHEMA_VERSION
    origin_authorities: tuple[CoordinateOriginAuthority, ...] = ()

    def __post_init__(self) -> None:
        _require_nonempty_str(self.schema_version, "schema_version")
        _require_nonempty_str(self.annotation_manifest_version, "annotation_manifest_version")
        _require_nonempty_str(self.coordinate_domain, "coordinate_domain")
        if (
            not isinstance(self.frozen_iou_threshold, Fraction)
            or self.frozen_iou_threshold <= 0
            or self.frozen_iou_threshold > 1
        ):
            raise ValueError("frozen_iou_threshold must be a Fraction in (0, 1]")
        if type(self.movement_units) is not tuple or not self.movement_units:
            raise ValueError("movement_units must be a non-empty tuple")
        if type(self.source_bindings) is not tuple or not self.source_bindings:
            raise ValueError("source_bindings must be a non-empty tuple")
        if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION:
            if type(self.origin_authorities) is not tuple or not self.origin_authorities:
                raise ValueError("v3 manifest requires committed origin authorities")
            if any(not isinstance(a, CoordinateOriginAuthority) for a in self.origin_authorities):
                raise TypeError("origin_authorities must contain CoordinateOriginAuthority")
            by_scope = {(a.source_id, a.source_sha256, a.source_revision_id, a.occurrence_id, a.selected_stream_index): a for a in self.origin_authorities}
            if len(by_scope) != len(self.origin_authorities):
                raise ValueError("duplicate origin authority scope")
            for record in (*self.source_bindings, *self.movement_units):
                stream_index = record.selected_stream_index if isinstance(record, VerifiedSourceOccurrenceBinding) else record.stream_index
                timebase = record.timebase
                scope = (record.source_id, record.source_sha256, record.source_revision_id, record.occurrence_id, stream_index)
                authority = by_scope.get(scope)
                if (authority is None or authority.coordinate_domain != self.coordinate_domain
                        or authority.coordinate_origin != record.coordinate_origin
                        or authority.timebase != timebase
                        or getattr(record, "origin_authority_commitment", None) != authority.commitment):
                    raise ValueError("manifest record lacks matching origin authority")
                if isinstance(record, VerifiedSourceOccurrenceBinding) and (record.selected_stream_index is None or record.timebase is None):
                    raise ValueError("v3 source binding lacks stream/timebase authority")
            if any(not u.identity_schema_version.endswith(".v2") for u in self.movement_units):
                raise ValueError("v3 manifest requires movement identity v2")

        seen_ids: set[str] = set()
        for unit in self.movement_units:
            if not isinstance(unit, MovementInstanceUnit):
                raise TypeError("movement_units must contain MovementInstanceUnit")
            if unit.annotation_manifest_version != self.annotation_manifest_version:
                raise ValueError("mixed annotation_manifest_version in MovementAnnotationManifest")
            if unit.coordinate_domain != self.coordinate_domain:
                raise ValueError("coordinate_domain mismatch in MovementAnnotationManifest")
            mid = unit.movement_instance_id
            if mid in seen_ids:
                raise ValueError(f"duplicate movement_instance_id in manifest: {mid}")
            seen_ids.add(mid)

        # Canonical ordering by movement_instance_id
        ordered_units = tuple(sorted(self.movement_units, key=lambda u: u.movement_instance_id))
        object.__setattr__(self, "movement_units", ordered_units)

        seen_bindings: set[tuple[object, ...]] = set()
        for b in self.source_bindings:
            if not isinstance(b, VerifiedSourceOccurrenceBinding):
                raise TypeError("source_bindings must contain VerifiedSourceOccurrenceBinding")
            key = (
                (b.source_id, b.source_sha256, b.source_revision_id, b.occurrence_id, b.selected_stream_index)
                if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION
                else (b.source_sha256, b.occurrence_id)
            )
            if key in seen_bindings:
                raise ValueError("duplicate source_sha256/occurrence_id in source_bindings")
            seen_bindings.add(key)

    @property
    def manifest_digest(self) -> str:
        """Canonical non-circular content digest over manifest schema, policy, bindings, and units."""
        body = {
            "schema_version": self.schema_version,
            "annotation_manifest_version": self.annotation_manifest_version,
            "coordinate_domain": self.coordinate_domain,
            "frozen_iou_threshold_num": self.frozen_iou_threshold.numerator,
            "frozen_iou_threshold_den": self.frozen_iou_threshold.denominator,
            "source_bindings": [
                {
                    "source_id": b.source_id,
                    "source_sha256": b.source_sha256,
                    "source_revision_id": b.source_revision_id,
                    "occurrence_id": b.occurrence_id,
                    **({"coordinate_origin": b.coordinate_origin,
                       "origin_authority_commitment": b.origin_authority_commitment,
                       "selected_stream_index": b.selected_stream_index,
                       "timebase_num": b.timebase.num if b.timebase else None,
                       "timebase_den": b.timebase.den if b.timebase else None}
                       if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION else {}),
                }
                for b in sorted(self.source_bindings, key=lambda x: (
                    (x.source_id, x.source_sha256, x.source_revision_id, x.occurrence_id,
                     x.selected_stream_index if x.selected_stream_index is not None else -1)
                    if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION
                    else (x.source_sha256, x.occurrence_id)))
            ],
            "movement_units": [
                {
                    "movement_instance_id": u.movement_instance_id,
                    "annotation_manifest_digest": u.annotation_manifest_digest,
                    **({"coordinate_origin": u.coordinate_origin,
                       "origin_authority_commitment": u.origin_authority_commitment}
                       if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION else {}),
                }
                for u in self.movement_units
            ],
            **({"origin_authorities": [a.commitment for a in sorted(self.origin_authorities, key=lambda x: (
                x.source_id, x.source_sha256, x.source_revision_id, x.occurrence_id, x.selected_stream_index))]}
               if self.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION else {}),
        }
        return digest_json(body)

    def resolve_binding(self, source_sha256: str, occurrence_id: str,
                        *, selected_stream_index: int | None = None) -> VerifiedSourceOccurrenceBinding | None:
        for b in self.source_bindings:
            if (b.source_sha256 == source_sha256 and b.occurrence_id == occurrence_id
                    and (selected_stream_index is None or b.selected_stream_index == selected_stream_index)):
                return b
        return None


@dataclass(frozen=True)
class VerifiedMovementAnnotationManifest:
    schema_version: str
    manifest: MovementAnnotationManifest
    commitment: str
    _verification_token: object = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._verification_token is not _VERIFIED_AUTHORITY_TOKEN:
            raise ValueError("verified movement manifest must come from the verifier")


def verify_movement_annotation_manifest(
    manifest: MovementAnnotationManifest, *, expected_manifest_digest: str
) -> VerifiedMovementAnnotationManifest:
    if not isinstance(manifest, MovementAnnotationManifest):
        raise ValueError("movement annotation manifest is invalid")
    if manifest.schema_version != MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION:
        raise ValueError("verified movement annotation requires schema v3")
    if manifest.manifest_digest != expected_manifest_digest:
        raise ValueError("movement annotation commitment mismatch")
    return VerifiedMovementAnnotationManifest(
        "vip.eval.verified_movement_annotation_manifest.v1", manifest, expected_manifest_digest,
        _VERIFIED_AUTHORITY_TOKEN
    )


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
    manifest: MovementAnnotationManifest,
    *,
    expected_manifest_digest: str,
) -> CandidateMappingResult:
    """Deterministically map a canonical POINT or VIDEO_WINDOW candidate against a verified manifest."""
    if not isinstance(manifest, MovementAnnotationManifest):
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    if type(expected_manifest_digest) is not str or manifest.manifest_digest != expected_manifest_digest:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    if manifest.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    return _map_candidate_coordinates(candidate, manifest)


def _map_candidate_coordinates(
    candidate: Union[PointCandidateIdentity, VideoWindowCandidateIdentity],
    manifest: MovementAnnotationManifest,
) -> CandidateMappingResult:
    if not isinstance(candidate, (PointCandidateIdentity, VideoWindowCandidateIdentity)):
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())

    if candidate.coordinate_domain != manifest.coordinate_domain:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())

    binding = manifest.resolve_binding(candidate.source_sha256, candidate.occurrence_id,
        selected_stream_index=(candidate.selected_stream_index
            if manifest.schema_version == MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION else None))
    if binding is None:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())

    if isinstance(candidate, PointCandidateIdentity):
        if candidate.source_revision_id != binding.source_revision_id:
            return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
        sample_sec = Fraction(candidate.source_sample_pts * candidate.timebase.num, candidate.timebase.den)
        matched = tuple(
            sorted(
                u.movement_instance_id
                for u in manifest.movement_units
                if (
                    u.source_id == binding.source_id
                    and u.source_sha256 == binding.source_sha256
                    and u.source_revision_id == binding.source_revision_id
                    and u.occurrence_id == binding.occurrence_id
                    and u.stream_index == candidate.selected_stream_index
                    and u.coordinate_domain == candidate.coordinate_domain
                    and u.coordinate_origin == binding.coordinate_origin
                    and u.start_seconds() <= sample_sec < u.end_seconds()
                )
            )
        )
    else:
        cand_start = Fraction(candidate.start_pts * candidate.timebase.num, candidate.timebase.den)
        cand_end = Fraction(candidate.end_pts_exclusive * candidate.timebase.num, candidate.timebase.den)
        matched_list: list[str] = []
        for u in manifest.movement_units:
            if not (
                u.source_id == binding.source_id
                and u.source_sha256 == binding.source_sha256
                and u.source_revision_id == binding.source_revision_id
                and u.occurrence_id == binding.occurrence_id
                and u.stream_index == candidate.selected_stream_index
                and u.coordinate_domain == candidate.coordinate_domain
                and u.coordinate_origin == binding.coordinate_origin
            ):
                continue
            u_start = u.start_seconds()
            u_end = u.end_seconds()
            inter = min(cand_end, u_end) - max(cand_start, u_start)
            if inter <= 0:
                continue
            union = max(cand_end, u_end) - min(cand_start, u_start)
            if union > 0 and (inter / union) >= manifest.frozen_iou_threshold:
                matched_list.append(u.movement_instance_id)
        matched = tuple(sorted(matched_list))

    if len(matched) == 0:
        return CandidateMappingResult(MappingOutcome.UNMAPPED, ())
    if len(matched) == 1:
        return CandidateMappingResult(MappingOutcome.UNIQUE_MAPPED, matched)
    return CandidateMappingResult(MappingOutcome.AMBIGUOUS, matched)


def map_candidate_to_movement_instances_v3(
    candidate: Union[PointCandidateIdentity, VideoWindowCandidateIdentity],
    verified_manifest: VerifiedMovementAnnotationManifest,
    *,
    candidate_origin_authority: CoordinateOriginAuthority,
    expected_candidate_origin_authority_commitment: str,
) -> CandidateMappingResult:
    """Map using v3 manifest and independently committed candidate origin authority."""
    if (not isinstance(verified_manifest, VerifiedMovementAnnotationManifest)
            or verified_manifest.schema_version != "vip.eval.verified_movement_annotation_manifest.v1"
            or verified_manifest.manifest.manifest_digest != verified_manifest.commitment
            or not isinstance(candidate, (PointCandidateIdentity, VideoWindowCandidateIdentity))
            or not isinstance(candidate_origin_authority, CoordinateOriginAuthority)
            or candidate_origin_authority.commitment != expected_candidate_origin_authority_commitment):
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    manifest = verified_manifest.manifest
    if manifest.schema_version != MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    binding = manifest.resolve_binding(candidate.source_sha256, candidate.occurrence_id,
        selected_stream_index=candidate.selected_stream_index)
    if binding is None:
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    scope = (binding.source_id, binding.source_sha256, binding.source_revision_id, binding.occurrence_id,
             binding.selected_stream_index, binding.timebase, manifest.coordinate_domain, binding.coordinate_origin)
    candidate_scope = (candidate_origin_authority.source_id, candidate_origin_authority.source_sha256,
                       candidate_origin_authority.source_revision_id, candidate_origin_authority.occurrence_id,
                       candidate_origin_authority.selected_stream_index, candidate_origin_authority.timebase,
                       candidate_origin_authority.coordinate_domain, candidate_origin_authority.coordinate_origin)
    if (scope != candidate_scope or binding.origin_authority_commitment != candidate_origin_authority.commitment
            or candidate.selected_stream_index != candidate_origin_authority.selected_stream_index
            or candidate.timebase != candidate_origin_authority.timebase
            or candidate.coordinate_domain != candidate_origin_authority.coordinate_domain):
        return CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
    # Enter coordinate comparisons only after stream/timebase authority matches.
    return _map_candidate_coordinates(candidate, manifest)


@dataclass(frozen=True)
class EvalAssetRecord:
    """Immutable evaluation asset record preserving distinct lineage axes (F75-03)."""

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

    def __post_init__(self) -> None:
        _require_nonempty_str(self.asset_id, "asset_id")
        _require_nonempty_str(self.source_id, "source_id")
        _require_nonempty_str(self.source_revision_id, "source_revision_id")
        _require_optional_nonempty_str(self.occurrence_id, "occurrence_id")
        _require_optional_nonempty_str(self.event_id, "event_id")
        _require_optional_nonempty_str(self.session_id, "session_id")
        _require_optional_nonempty_str(self.performer_group_id, "performer_group_id")
        _require_optional_nonempty_str(self.group_id, "group_id")
        _require_optional_nonempty_str(self.derived_from_asset_id, "derived_from_asset_id")
        _require_optional_nonempty_str(self.dup_cluster_id, "dup_cluster_id")
        _require_sha256_hex(self.exact_dup_sha256, "exact_dup_sha256")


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
    """Immutable metric value enforcing OBSERVED/NOT_OBSERVED invariants (F75-03)."""

    status: ObservationStatus
    value: float | int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, ObservationStatus):
            raise TypeError("status must be ObservationStatus")
        if self.status == ObservationStatus.NOT_OBSERVED:
            if self.value is not None:
                raise ValueError("NOT_OBSERVED MetricValue must have value=None")
        else:
            if type(self.value) not in (int, float) or not math.isfinite(float(self.value)):
                raise ValueError("OBSERVED MetricValue must have a finite int/float value")


@dataclass(frozen=True)
class EvalJudgmentRecord:
    """Immutable judgment record with strict validation and fail-closed human-gold gate (F75-01, F75-03)."""

    query_id: str
    movement_instance_id: str
    track: JudgmentTrack
    relevance: RelevanceLabel
    annotation_version: str
    provenance_ref: str
    manifest_id: str
    evaluation_domain: EvaluationDomain
    schema_version: str = JUDGMENT_RECORD_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _require_nonempty_str(self.query_id, "query_id")
        _require_nonempty_str(self.movement_instance_id, "movement_instance_id")
        if not isinstance(self.track, JudgmentTrack):
            raise TypeError("track must be JudgmentTrack")
        if not isinstance(self.relevance, RelevanceLabel):
            raise TypeError("relevance must be RelevanceLabel")
        _require_nonempty_str(self.annotation_version, "annotation_version")
        _require_nonempty_str(self.provenance_ref, "provenance_ref")
        _require_nonempty_str(self.manifest_id, "manifest_id")
        if not isinstance(self.evaluation_domain, EvaluationDomain):
            raise TypeError("evaluation_domain must be EvaluationDomain")
        _require_nonempty_str(self.schema_version, "schema_version")

    @property
    def judgment_digest(self) -> str:
        return digest_json(
            {
                "schema_version": self.schema_version,
                "query_id": self.query_id,
                "movement_instance_id": self.movement_instance_id,
                "track": self.track.value,
                "relevance": self.relevance.value,
                "annotation_version": self.annotation_version,
                "provenance_ref": self.provenance_ref,
                "manifest_id": self.manifest_id,
                "evaluation_domain": self.evaluation_domain.value,
            }
        )

    def establishes_real_human_gold(self) -> bool:
        """Fail-closed in P6-T1: no judgment record independently establishes real human gold."""
        return False


@dataclass(frozen=True)
class EvalJudgmentRecordV2(EvalJudgmentRecord):
    """Versioned judgment record projection used by independent authorities."""

    schema_version: str = JUDGMENT_RECORD_V2_SCHEMA_VERSION

    def __post_init__(self) -> None:
        EvalJudgmentRecord.__post_init__(self)
        if self.schema_version != JUDGMENT_RECORD_V2_SCHEMA_VERSION:
            raise ValueError("EvalJudgmentRecordV2 requires vip.eval.judgment_record.v2")

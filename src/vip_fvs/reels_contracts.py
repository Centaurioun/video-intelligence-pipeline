"""Frozen Wave 0 shared contracts bridging Gate-0 / Gate-3 with M1–M6.

This module defines immutable, validated, canonical-JSON-digestable shared
contracts for:
- ``OccurrenceStreamBinding`` (``vip_fvs.source_occurrence_attribution.v1``)
- ``MeasuredClipWithHandles`` (``vip_fvs.measured_clip_with_handles.v1``)
- ``ProposalClipPlacement`` (``vip_fvs.proposal_clip_placement.v1``)
- ``ReelsProposalVariant`` (``vip_fvs.reels_proposal_variant.v1``)
- ``ReelsProposalSet`` (``vip_fvs.reels_proposal_set.v1``)
- ``EditableTimelineInterchange`` (``vip_fvs.editable_timeline_interchange.v1``)

Plus Erratum A exact-rational / IEEE-754 float64 precision helpers, OTIO
``clip.metadata["vip_fvs"]`` provenance & digest verification, and the explicit
Gate-3 ``EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")`` bridge.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from dataclasses import dataclass
from fractions import Fraction
import json
import math
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Literal

from gate0.canonical_json import canonical_json_bytes
from gate0.identity import digest_bytes, validate_digest
from gate3.authority import RECORD_KIND_REFINEMENT, assert_evidence_digest, is_refusal
from gate3.editorial import EditorialDecision
from gate3.placement import TimelinePlacement, validate_placement_set
from gate3.plan import EditPlanRevision, new_revision as new_edit_plan_revision
from gate3.rational import Rational, TimeBase
from gate3.refinement import is_binding_eligible
from gate3.timeline import TimelineDomain


# ---------------------------------------------------------------------------
# Schema version constants, numeric bounds, and status tuples
# ---------------------------------------------------------------------------

OCCURRENCE_STREAM_BINDING_SCHEMA = "vip_fvs.source_occurrence_attribution.v1"
MEASURED_CLIP_WITH_HANDLES_SCHEMA = "vip_fvs.measured_clip_with_handles.v1"
PROPOSAL_CLIP_PLACEMENT_SCHEMA = "vip_fvs.proposal_clip_placement.v1"
REELS_PROPOSAL_VARIANT_SCHEMA = "vip_fvs.reels_proposal_variant.v1"
REELS_PROPOSAL_SET_SCHEMA = "vip_fvs.reels_proposal_set.v1"
EDITABLE_TIMELINE_INTERCHANGE_SCHEMA = "vip_fvs.editable_timeline_interchange.v1"
OTIO_CLIP_PROVENANCE_SCHEMA = "vip_fvs.otio_clip_provenance.v1"

MULTI_SOURCE_MANIFEST_V1_SCHEMA = "vip_fvs.multi_source_manifest.v1"
MULTI_SOURCE_MANIFEST_V1_1_SCHEMA = "vip_fvs.multi_source_manifest.v1.1"

MAX_FLOAT64_EXACT_INT: int = 2**53

EVIDENCE_CLASSES = (
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
)
NOT_OBSERVED = "NOT_OBSERVED"

STREAM_ATTRIBUTION_STATES = ("VERIFIED", "UNESTABLISHED")
OCCURRENCE_IDENTITY_STATES = ("VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST")
END_BOUNDARY_EVIDENCE_VALUES = (
    "OBSERVED_NEXT_FRAME_PTS",
    "DERIVED_STREAM_TAIL",
    "DERIVED_CONTAINER_DURATION_TAIL",
)
TAIL_END_BOUNDARY_EVIDENCE_VALUES = (
    "DERIVED_STREAM_TAIL",
    "DERIVED_CONTAINER_DURATION_TAIL",
)
INTERVAL_END_STATES = ("OBSERVED", "DERIVED_NOT_OBSERVED")
LAST_FRAME_EXTENT_STATES = ("OBSERVED", "UNCERTAIN")
OUT_OF_BOUNDS_POLICIES = ("REFUSE", "CLIP_TO_BOUNDARY")

OTIO_SCHEMA_MODES = ("OPENTIMELINEIO", "EXPERIMENTAL_OTIO_LIKE")
OTIO_COMPAT_VERIFIED = "VERIFIED"
OTIO_COMPAT_EXPERIMENTAL_LIKE = "EXPERIMENTAL_OTIO_LIKE"
OTIO_LIBRARY_VERIFICATION_STATES = ("VERIFIED", "NOT_OBSERVED")
EXTERNAL_NLE_IMPORT_STATES = ("NOT_OBSERVED",)
PROPOSAL_SET_STATUSES = ("PROPOSAL", "INSUFFICIENT_DIVERSITY")


# ---------------------------------------------------------------------------
# Canonical error / refusal token constants
# ---------------------------------------------------------------------------

CANDIDATE_STREAM_IDENTITY_UNESTABLISHED = "CANDIDATE_STREAM_IDENTITY_UNESTABLISHED"
OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST = "OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST"
SOURCE_OCCURRENCE_AMBIGUOUS = "SOURCE_OCCURRENCE_AMBIGUOUS"
MULTI_SOURCE_HIT_STREAM_MISMATCH = "MULTI_SOURCE_HIT_STREAM_MISMATCH"
MULTI_SOURCE_LOCATION_SET_MISMATCH = "MULTI_SOURCE_LOCATION_SET_MISMATCH"
MULTI_SOURCE_STREAM_SELECTION_CONFLICT = "MULTI_SOURCE_STREAM_SELECTION_CONFLICT"

DUPLICATE_PTS_BOUNDARY_AMBIGUOUS = "DUPLICATE_PTS_BOUNDARY_AMBIGUOUS"
TERMINAL_FRAME_EXTENT_UNCERTAIN = "TERMINAL_FRAME_EXTENT_UNCERTAIN"
TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL = (
    "TERMINAL_FRAME_EXTENT_UNCERTAIN_CLIPPED_TO_LAST_OBSERVED_PTS"
)
DISCONTINUITY_SPANNED = "DISCONTINUITY_SPANNED"
TIMEBASE_MISMATCH = "TIMEBASE_MISMATCH"
STREAM_IDENTITY_MISMATCH = "STREAM_IDENTITY_MISMATCH"

INSUFFICIENT_DIVERSITY = "INSUFFICIENT_DIVERSITY"

OTIO_FLOAT64_CAPACITY_EXCEEDED = "OTIO_FLOAT64_CAPACITY_EXCEEDED"
OTIO_PROVENANCE_METADATA_MISSING = "OTIO_PROVENANCE_METADATA_MISSING"
OTIO_PROVENANCE_METADATA_TAMPERED = "OTIO_PROVENANCE_METADATA_TAMPERED"

# Aliases with ERR_ prefix for uniform downstream consumption
ERR_CANDIDATE_STREAM_IDENTITY_UNESTABLISHED = CANDIDATE_STREAM_IDENTITY_UNESTABLISHED
ERR_OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST = OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST
ERR_SOURCE_OCCURRENCE_AMBIGUOUS = SOURCE_OCCURRENCE_AMBIGUOUS
ERR_MULTI_SOURCE_HIT_STREAM_MISMATCH = MULTI_SOURCE_HIT_STREAM_MISMATCH
ERR_MULTI_SOURCE_LOCATION_SET_MISMATCH = MULTI_SOURCE_LOCATION_SET_MISMATCH
ERR_MULTI_SOURCE_STREAM_SELECTION_CONFLICT = MULTI_SOURCE_STREAM_SELECTION_CONFLICT
ERR_DUPLICATE_PTS_BOUNDARY_AMBIGUOUS = DUPLICATE_PTS_BOUNDARY_AMBIGUOUS
ERR_TERMINAL_FRAME_EXTENT_UNCERTAIN = TERMINAL_FRAME_EXTENT_UNCERTAIN
ERR_TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL = TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
ERR_DISCONTINUITY_SPANNED = DISCONTINUITY_SPANNED
ERR_TIMEBASE_MISMATCH = TIMEBASE_MISMATCH
ERR_STREAM_IDENTITY_MISMATCH = STREAM_IDENTITY_MISMATCH
ERR_INSUFFICIENT_DIVERSITY = INSUFFICIENT_DIVERSITY
ERR_OTIO_FLOAT64_CAPACITY_EXCEEDED = OTIO_FLOAT64_CAPACITY_EXCEEDED
ERR_OTIO_PROVENANCE_METADATA_MISSING = OTIO_PROVENANCE_METADATA_MISSING
ERR_OTIO_PROVENANCE_METADATA_TAMPERED = OTIO_PROVENANCE_METADATA_TAMPERED


class ReelsContractError(ValueError):
    """Fail-closed contract validation error (subclass of ValueError)."""


_HEX64_ANY_CASE_RE = re.compile(r"[0-9a-fA-F]{64}")


# ---------------------------------------------------------------------------
# Internal & exported validation / freeze-thaw / canonical JSON helpers
# ---------------------------------------------------------------------------


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _require_non_empty_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReelsContractError(f"{name} must be a non-empty string")
    return value


def _require_exact_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an exact int (not bool/float)")
    if minimum is not None and value < minimum:
        raise ReelsContractError(f"{name} must be >= {minimum}, got {value}")
    return value


def _require_sha256(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ReelsContractError(f"{name} must be a lowercase 64-hex SHA-256 digest")
    try:
        validate_digest(value)
    except ValueError as exc:
        raise ReelsContractError(f"{name} must be a lowercase 64-hex SHA-256 digest: {exc}") from exc
    return value


def _require_record_digest(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ReelsContractError(f"{name} must be a non-empty 64-hex SHA-256 string")
    return _require_sha256(value, name)


def _is_64_hex(value: str) -> bool:
    return _HEX64_ANY_CASE_RE.fullmatch(value) is not None


def sha256_hex(data: bytes) -> str:
    """Compute lowercase SHA-256 hex digest using frozen Gate-0 identity."""
    return digest_bytes(data)


def canonicalize_for_json(value: Any, *, path: str = "$") -> Any:
    """Recursively normalize Python / Gate-3 / contract values for Gate-0 canonical JSON."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"canonical JSON does not permit non-finite float at {path}")
        return value
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    if isinstance(value, Rational):
        return {"numerator": value.numerator, "denominator": value.denominator}
    if isinstance(value, TimeBase):
        return {"num": value.num, "den": value.den}
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                raise ValueError(f"canonical JSON mapping keys must be strings at {path}")
            out[k] = canonicalize_for_json(v, path=f"{path}.{k}")
        return out
    if isinstance(value, (list, tuple)):
        return [canonicalize_for_json(item, path=f"{path}[{i}]") for i, item in enumerate(value)]
    to_record = getattr(value, "to_record", None)
    if callable(to_record):
        return canonicalize_for_json(to_record(), path=path)
    raise TypeError(f"unsupported canonical JSON value at {path}: {type(value).__name__}")


def canonical_json_bytes_for(value: Any) -> bytes:
    """Serialize ``value`` to deterministic compact UTF-8 canonical JSON bytes."""
    return canonical_json_bytes(canonicalize_for_json(value))


def canonical_json_digest(value: Any) -> str:
    """Compute SHA-256 digest over ``canonical_json_bytes_for(value)``."""
    return digest_bytes(canonical_json_bytes_for(value))


def freeze_value(value: Any, *, path: str = "$") -> Any:
    """Recursively freeze mappings and sequences into MappingProxyType and tuple."""
    if isinstance(value, Mapping):
        frozen: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                raise ValueError(f"frozen mapping keys must be strings at {path}")
            frozen[k] = freeze_value(v, path=f"{path}.{k}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(freeze_value(item, path=f"{path}[{i}]") for i, item in enumerate(value))
    if isinstance(value, (set, frozenset, bytes, bytearray)):
        raise TypeError(f"unsupported container type at {path}: {type(value).__name__}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"non-finite float at {path}")
    if value is None or isinstance(value, (bool, int, float, str, Fraction, Rational, TimeBase, Path)):
        return value
    return copy.deepcopy(value)


def thaw_value(value: Any) -> Any:
    """Recursively thaw MappingProxyType/Mapping and tuple/list into plain dict/list."""
    if isinstance(value, Mapping):
        return {k: thaw_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [thaw_value(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str, Fraction, Rational, TimeBase, Path)):
        return value
    return copy.deepcopy(value)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        out[key] = val
    return out


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant not permitted: {token!r}")


def load_canonical_json_bytes(raw: bytes) -> Any:
    """Parse UTF-8 JSON bytes while rejecting duplicate keys and NaN/Infinity."""
    if not isinstance(raw, bytes):
        raise TypeError("raw canonical JSON input must be bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("canonical JSON bytes must be valid UTF-8") from exc
    return json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_non_finite_constant,
    )


# ---------------------------------------------------------------------------
# Erratum A exact-rational & IEEE-754 float64 precision helpers
# ---------------------------------------------------------------------------


def _normalize_timebase_pair(tb: tuple[int, int] | TimeBase) -> tuple[int, int]:
    if isinstance(tb, TimeBase):
        return tb.num, tb.den
    if isinstance(tb, (tuple, list)) and len(tb) == 2:
        num = _require_exact_int(tb[0], "timebase_num", minimum=1)
        den = _require_exact_int(tb[1], "timebase_den", minimum=1)
        return num, den
    raise TypeError("timebase must be a TimeBase or (num, den) tuple")


def source_time_rational(pts: int, timebase_num: int, timebase_den: int) -> Fraction:
    """Exact source time in seconds: ``Fraction(pts * timebase_num, timebase_den)``."""
    p = _require_exact_int(pts, "pts")
    num = _require_exact_int(timebase_num, "timebase_num", minimum=1)
    den = _require_exact_int(timebase_den, "timebase_den", minimum=1)
    return Fraction(p * num, den)


def shared_timeline_rate(timebases: Sequence[tuple[int, int] | TimeBase]) -> int:
    """Exact shared destination timeline rate ``R_tl = lcm(reduced denominators)``."""
    if not timebases:
        raise ReelsContractError("at least one timebase is required to compute shared_timeline_rate")
    reduced_dens: list[int] = []
    for tb in timebases:
        num, den = _normalize_timebase_pair(tb)
        reduced_dens.append(Fraction(num, den).denominator)
    return math.lcm(*reduced_dens)


def shared_timeline_timebase(timebases: Sequence[tuple[int, int] | TimeBase]) -> Fraction:
    """Exact shared destination timeline timebase ``B_tl = Fraction(1, R_tl)``."""
    return Fraction(1, shared_timeline_rate(timebases))


def source_pts_to_timeline_ticks(
    pts: int,
    timebase_num: int,
    timebase_den: int,
    timeline_rate: int,
) -> int:
    """Convert exact source PTS at ``timebase_num/timebase_den`` to exact ticks at ``1/timeline_rate``."""
    p = _require_exact_int(pts, "pts")
    num = _require_exact_int(timebase_num, "timebase_num", minimum=1)
    den = _require_exact_int(timebase_den, "timebase_den", minimum=1)
    r_tl = _require_exact_int(timeline_rate, "timeline_rate", minimum=1)
    frac = Fraction(num, den)
    if r_tl % frac.denominator != 0:
        raise ReelsContractError(
            f"timeline_rate {r_tl} is not divisible by reduced timebase denominator {frac.denominator}"
        )
    return p * frac.numerator * (r_tl // frac.denominator)


def source_duration_to_timeline_ticks(
    start_pts: int,
    end_pts: int,
    timebase_num: int,
    timebase_den: int,
    timeline_rate: int,
) -> int:
    """Convert exact half-open source duration ``[start_pts, end_pts)`` to destination timeline ticks."""
    s = _require_exact_int(start_pts, "start_pts")
    e = _require_exact_int(end_pts, "end_pts")
    if e <= s:
        raise ReelsContractError(f"end_pts ({e}) must be strictly greater than start_pts ({s})")
    return source_pts_to_timeline_ticks(e - s, timebase_num, timebase_den, timeline_rate)


def check_float64_exact_rational(
    value: float | int,
    rate: float | int,
    expected: Fraction,
) -> bool:
    """Check IEEE-754 float64 exact-integer & exact-rational equivalence without ``int()`` truncation."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        return False
    if not isinstance(expected, Fraction):
        return False
    if isinstance(value, int) and abs(value) > MAX_FLOAT64_EXACT_INT:
        return False
    if isinstance(rate, int) and (rate <= 0 or rate > MAX_FLOAT64_EXACT_INT):
        return False
    val_f = float(value)
    rate_f = float(rate)
    if not math.isfinite(val_f) or not math.isfinite(rate_f) or rate_f <= 0.0:
        return False
    if not val_f.is_integer() or not rate_f.is_integer():
        return False
    if abs(val_f) > MAX_FLOAT64_EXACT_INT or rate_f > MAX_FLOAT64_EXACT_INT:
        return False
    return (Fraction(val_f) / Fraction(rate_f)) == expected


def otio_rational_time_components(
    ticks: int,
    timebase_num: int,
    timebase_den: int,
    *,
    strict: bool = True,
) -> tuple[float, float, bool]:
    """Return ``(value_float, rate_float, exact)`` for OTIO ``RationalTime(value, rate)``.

    Expresses time with ``value = float(ticks * timebase_num)`` and
    ``rate = float(timebase_den)`` so rational equivalence matches
    ``Fraction(ticks * timebase_num, timebase_den)`` within IEEE-754 float64
    exact integer capacity (``<= 2**53``).
    """
    t = _require_exact_int(ticks, "ticks")
    num = _require_exact_int(timebase_num, "timebase_num", minimum=1)
    den = _require_exact_int(timebase_den, "timebase_den", minimum=1)
    if not isinstance(strict, bool):
        raise TypeError("strict must be bool")

    scaled_value = t * num
    expected = Fraction(scaled_value, den)
    within_capacity = abs(scaled_value) <= MAX_FLOAT64_EXACT_INT and den <= MAX_FLOAT64_EXACT_INT
    if not within_capacity:
        if strict:
            raise ReelsContractError(OTIO_FLOAT64_CAPACITY_EXCEEDED)
        try:
            value_f = float(scaled_value)
        except OverflowError:
            value_f = math.inf if scaled_value >= 0 else -math.inf
        try:
            rate_f = float(den)
        except OverflowError:
            rate_f = math.inf
        return value_f, rate_f, False

    value_f = float(scaled_value)
    rate_f = float(den)
    exact = check_float64_exact_rational(value_f, rate_f, expected)

    if not exact and strict:
        raise ReelsContractError(OTIO_FLOAT64_CAPACITY_EXCEEDED)
    return value_f, rate_f, exact


# ---------------------------------------------------------------------------
# Contract 1: OccurrenceStreamBinding (vip_fvs.source_occurrence_attribution.v1)
# ---------------------------------------------------------------------------

_OCCURRENCE_STREAM_BINDING_FIELDS = (
    "schema_version",
    "occurrence_id",
    "revision_id",
    "content_id",
    "source_path",
    "source_sha256",
    "selected_stream_index",
    "stream_attribution_state",
    "occurrence_identity_state",
    "inventory_digest",
    "manifest_digest",
    "row_id",
    "generation_id",
    "space_id",
)


@dataclass(frozen=True)
class OccurrenceStreamBinding:
    """Provenance-verified binding of one source occurrence and video stream (Erratum B)."""

    occurrence_id: str | None
    revision_id: str
    content_id: str
    source_path: str
    source_sha256: str
    selected_stream_index: int | None
    stream_attribution_state: Literal["VERIFIED", "UNESTABLISHED"]
    occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]
    inventory_digest: str
    manifest_digest: str
    row_id: int
    generation_id: str
    space_id: str
    schema_version: str = OCCURRENCE_STREAM_BINDING_SCHEMA

    def __post_init__(self) -> None:
        if self.schema_version != OCCURRENCE_STREAM_BINDING_SCHEMA:
            raise ReelsContractError(
                f"schema_version must equal {OCCURRENCE_STREAM_BINDING_SCHEMA!r}"
            )
        _require_non_empty_str(self.revision_id, "revision_id")
        if _is_64_hex(self.revision_id):
            raise ReelsContractError("revision_id must remain distinct from a 64-hex digest")
        _require_non_empty_str(self.content_id, "content_id")
        _require_non_empty_str(self.generation_id, "generation_id")
        _require_non_empty_str(self.space_id, "space_id")

        if not isinstance(self.source_path, str) or not self.source_path.strip() or "\x00" in self.source_path:
            raise ReelsContractError("source_path must be a non-empty path string without NUL")

        _require_sha256(self.source_sha256, "source_sha256")
        _require_sha256(self.inventory_digest, "inventory_digest")
        _require_sha256(self.manifest_digest, "manifest_digest")
        _require_exact_int(self.row_id, "row_id", minimum=0)

        if self.stream_attribution_state not in STREAM_ATTRIBUTION_STATES:
            raise ReelsContractError(
                f"invalid stream_attribution_state: {self.stream_attribution_state!r}"
            )
        if self.stream_attribution_state == "VERIFIED":
            if self.selected_stream_index is None:
                raise ReelsContractError(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED)
            _require_exact_int(self.selected_stream_index, "selected_stream_index", minimum=0)
        else:
            if self.selected_stream_index is not None:
                raise ReelsContractError(
                    "UNESTABLISHED stream attribution must have selected_stream_index=None"
                )

        if self.occurrence_identity_state not in OCCURRENCE_IDENTITY_STATES:
            raise ReelsContractError(
                f"invalid occurrence_identity_state: {self.occurrence_identity_state!r}"
            )

        if self.occurrence_id is not None:
            _require_non_empty_str(self.occurrence_id, "occurrence_id")
            if _is_64_hex(self.occurrence_id):
                raise ReelsContractError("occurrence_id must remain distinct from a 64-hex digest")
            if self.occurrence_id == self.revision_id:
                raise ReelsContractError(
                    "Erratum B violation: occurrence_id must never equal or be synthesized from revision_id"
                )
            if self.occurrence_id == self.source_sha256:
                raise ReelsContractError("occurrence_id must never equal source_sha256")

        if self.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST":
            if self.occurrence_id is not None:
                raise ReelsContractError(
                    "NOT_RECORDED_IN_V1_MANIFEST requires occurrence_id=None"
                )
        else:
            if self.occurrence_id is None:
                raise ReelsContractError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)

    def require_verified_stream(self) -> int:
        """Return verified ``selected_stream_index`` or fail closed."""
        if (
            self.stream_attribution_state != "VERIFIED"
            or isinstance(self.selected_stream_index, bool)
            or not isinstance(self.selected_stream_index, int)
            or self.selected_stream_index < 0
        ):
            raise ReelsContractError(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED)
        return self.selected_stream_index

    def require_verified_occurrence(self) -> str:
        """Return verified ``occurrence_id`` or fail closed."""
        if (
            self.occurrence_identity_state != "VERIFIED"
            or not isinstance(self.occurrence_id, str)
            or not self.occurrence_id.strip()
            or self.occurrence_id == self.revision_id
        ):
            raise ReelsContractError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return self.occurrence_id

    def require_verified_attribution(self) -> tuple[str, int]:
        """Return ``(occurrence_id, selected_stream_index)`` or fail closed."""
        return self.require_verified_occurrence(), self.require_verified_stream()

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "occurrence_id": self.occurrence_id,
            "revision_id": self.revision_id,
            "content_id": self.content_id,
            "source_path": self.source_path,
            "source_sha256": self.source_sha256,
            "selected_stream_index": self.selected_stream_index,
            "stream_attribution_state": self.stream_attribution_state,
            "occurrence_identity_state": self.occurrence_identity_state,
            "inventory_digest": self.inventory_digest,
            "manifest_digest": self.manifest_digest,
            "row_id": self.row_id,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
        }

    def digest(self) -> str:
        return canonical_json_digest(self.to_record())

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> OccurrenceStreamBinding:
        if not isinstance(record, Mapping):
            raise TypeError("OccurrenceStreamBinding record must be a Mapping")
        if set(record.keys()) != set(_OCCURRENCE_STREAM_BINDING_FIELDS):
            raise ReelsContractError("OccurrenceStreamBinding record keys mismatch")
        return cls(
            occurrence_id=record["occurrence_id"],
            revision_id=record["revision_id"],
            content_id=record["content_id"],
            source_path=record["source_path"],
            source_sha256=record["source_sha256"],
            selected_stream_index=record["selected_stream_index"],
            stream_attribution_state=record["stream_attribution_state"],
            occurrence_identity_state=record["occurrence_identity_state"],
            inventory_digest=record["inventory_digest"],
            manifest_digest=record["manifest_digest"],
            row_id=record["row_id"],
            generation_id=record["generation_id"],
            space_id=record["space_id"],
            schema_version=record["schema_version"],
        )

    @classmethod
    def from_candidate(
        cls,
        candidate: Any,
        *,
        manifest_digest: str,
        inventory_digest: str,
        occurrence_id: str | None = None,
        occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] | None = None,
        row_id: int | None = None,
    ) -> OccurrenceStreamBinding:
        """Duck-typed adapter from M1 candidate/mapping without importing M1 modules."""
        revision_id = _get(candidate, "revision_id")
        content_id = _get(candidate, "content_id")
        source_path = _get(candidate, "source_path")
        if isinstance(source_path, Path):
            source_path = str(source_path)
        source_sha256 = _get(candidate, "source_sha256")
        generation_id = _get(candidate, "generation_id")
        space_id = _get(candidate, "space_id")

        resolved_occ_id = occurrence_id if occurrence_id is not None else _get(candidate, "occurrence_id")
        resolved_occ_state = (
            occurrence_identity_state
            if occurrence_identity_state is not None
            else _get(candidate, "occurrence_identity_state")
        )
        if resolved_occ_state is None:
            resolved_occ_state = (
                "VERIFIED" if resolved_occ_id is not None else "NOT_RECORDED_IN_V1_MANIFEST"
            )

        raw_stream = _get(candidate, "selected_stream_index")
        raw_stream_state = _get(candidate, "stream_attribution_state")
        if raw_stream_state is None:
            if raw_stream is None:
                resolved_stream_idx: int | None = None
                resolved_stream_state: Literal["VERIFIED", "UNESTABLISHED"] = "UNESTABLISHED"
            else:
                resolved_stream_idx = _require_exact_int(
                    raw_stream, "selected_stream_index", minimum=0
                )
                resolved_stream_state = "VERIFIED"
        else:
            resolved_stream_idx = raw_stream
            resolved_stream_state = raw_stream_state

        resolved_row_id = row_id if row_id is not None else _get(candidate, "row_id")
        if resolved_row_id is None:
            raise ReelsContractError("OCCURRENCE_ROW_ID_REQUIRED")

        return cls(
            occurrence_id=resolved_occ_id,
            revision_id=revision_id,
            content_id=content_id,
            source_path=source_path,
            source_sha256=source_sha256,
            selected_stream_index=resolved_stream_idx,
            stream_attribution_state=resolved_stream_state,
            occurrence_identity_state=resolved_occ_state,
            inventory_digest=inventory_digest,
            manifest_digest=manifest_digest,
            row_id=resolved_row_id,
            generation_id=generation_id,
            space_id=space_id,
        )


# ---------------------------------------------------------------------------
# Contract 2: MeasuredClipWithHandles (vip_fvs.measured_clip_with_handles.v1)
# ---------------------------------------------------------------------------


def _validate_gate3_refinement_dict(ref_dict: dict[str, Any], label: str) -> dict[str, Any]:
    if "blocked" in ref_dict:
        raise ReelsContractError(f"{label} is blocked: {ref_dict.get('blocked')!r}")
    if ref_dict.get("evidence_class") != "MEASURED":
        raise ReelsContractError(f"{label} evidence_class must be MEASURED")
    if ref_dict.get("time_domain") != "source_pts":
        raise ReelsContractError(f"{label} time_domain must be 'source_pts'")
    if ref_dict.get("endpoint_semantics") != "half_open":
        raise ReelsContractError(f"{label} endpoint_semantics must be 'half_open'")

    digest_check = assert_evidence_digest(RECORD_KIND_REFINEMENT, ref_dict)
    if is_refusal(digest_check) or not isinstance(digest_check, str):
        reason = getattr(digest_check, "reason", "UNKNOWN")
        raise ReelsContractError(f"{label} failed Gate-3 authority digest check: {reason}")
    if is_binding_eligible(ref_dict) is not True:
        raise ReelsContractError(f"{label} failed Gate-3 is_binding_eligible byte-bound check")
    return ref_dict


def _extract_time_base(ref_dict: Mapping[str, Any], label: str) -> tuple[int, int]:
    tb = ref_dict.get("time_base")
    if not isinstance(tb, Mapping):
        raise ReelsContractError(f"{label} time_base must be a mapping")
    num = _require_exact_int(tb.get("num"), f"{label}.time_base.num", minimum=1)
    den = _require_exact_int(tb.get("den"), f"{label}.time_base.den", minimum=1)
    return num, den


_MEASURED_CLIP_WITH_HANDLES_FIELDS = (
    "schema_version",
    "clip_id",
    "occurrence_binding",
    "core_refinement",
    "handle_refinement",
    "end_is_stream_tail",
    "end_boundary_evidence",
    "interval_end_state",
    "last_frame_extent_state",
    "tail_derivation",
    "tail_handle_clipped_reason",
    "uncertainty",
    "evidence_class",
    "binding_eligible",
    "clip_digest",
)


@dataclass(frozen=True)
class MeasuredClipWithHandles:
    """Byte-bound measured source-native clip with core and handle Gate-3 refinements."""

    clip_id: str
    occurrence_binding: OccurrenceStreamBinding
    core_refinement: Mapping[str, Any]
    handle_refinement: Mapping[str, Any]
    end_is_stream_tail: bool
    end_boundary_evidence: Literal[
        "OBSERVED_NEXT_FRAME_PTS",
        "DERIVED_STREAM_TAIL",
        "DERIVED_CONTAINER_DURATION_TAIL",
    ]
    interval_end_state: Literal["OBSERVED", "DERIVED_NOT_OBSERVED"]
    last_frame_extent_state: Literal["OBSERVED", "UNCERTAIN"]
    tail_derivation: str | None = None
    tail_handle_clipped_reason: str | None = None
    uncertainty: tuple[Mapping[str, Any], ...] = ()
    evidence_class: Literal["MEASURED"] = "MEASURED"
    binding_eligible: bool = True
    schema_version: str = MEASURED_CLIP_WITH_HANDLES_SCHEMA
    clip_digest: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != MEASURED_CLIP_WITH_HANDLES_SCHEMA:
            raise ReelsContractError(
                f"schema_version must equal {MEASURED_CLIP_WITH_HANDLES_SCHEMA!r}"
            )
        _require_non_empty_str(self.clip_id, "clip_id")
        if self.evidence_class != "MEASURED":
            raise ReelsContractError("MeasuredClipWithHandles evidence_class must be 'MEASURED'")
        if self.binding_eligible is not True:
            raise ReelsContractError("MeasuredClipWithHandles binding_eligible must be True")
        if not isinstance(self.end_is_stream_tail, bool):
            raise TypeError("end_is_stream_tail must be bool")
        if not isinstance(self.occurrence_binding, OccurrenceStreamBinding):
            raise TypeError("occurrence_binding must be OccurrenceStreamBinding")

        verified_stream = self.occurrence_binding.require_verified_stream()

        if not isinstance(self.core_refinement, Mapping):
            raise TypeError("core_refinement must be a Mapping")
        if not isinstance(self.handle_refinement, Mapping):
            raise TypeError("handle_refinement must be a Mapping")

        # Deep-thaw before Gate-3 authority & binding checks (MappingProxyType breaks authority.py)
        core_dict = thaw_value(self.core_refinement)
        handle_dict = thaw_value(self.handle_refinement)
        if not isinstance(core_dict, dict) or not isinstance(handle_dict, dict):
            raise TypeError("thawed refinements must be dict")

        _validate_gate3_refinement_dict(core_dict, "core_refinement")
        _validate_gate3_refinement_dict(handle_dict, "handle_refinement")

        # Cross-bind identities to OccurrenceStreamBinding
        for label, rec in (("core_refinement", core_dict), ("handle_refinement", handle_dict)):
            if rec.get("source_content_digest") != self.occurrence_binding.source_sha256:
                raise ReelsContractError(
                    f"{label} source_content_digest mismatches occurrence_binding.source_sha256"
                )
            if rec.get("source_revision_id") != self.occurrence_binding.revision_id:
                raise ReelsContractError(
                    f"{label} source_revision_id mismatches occurrence_binding.revision_id"
                )
            if rec.get("stream_index") != verified_stream:
                raise ReelsContractError(STREAM_IDENTITY_MISMATCH)

        core_tb = _extract_time_base(core_dict, "core_refinement")
        handle_tb = _extract_time_base(handle_dict, "handle_refinement")
        if core_tb != handle_tb:
            raise ReelsContractError(TIMEBASE_MISMATCH)

        core_start = _require_exact_int(core_dict.get("start_ticks"), "core_start_ticks")
        core_end = _require_exact_int(core_dict.get("end_ticks"), "core_end_ticks")
        handle_start = _require_exact_int(handle_dict.get("start_ticks"), "handle_start_ticks")
        handle_end = _require_exact_int(handle_dict.get("end_ticks"), "handle_end_ticks")

        if not (handle_start <= core_start < core_end <= handle_end):
            raise ReelsContractError(
                f"handle span [{handle_start}, {handle_end}) must cover core span [{core_start}, {core_end})"
            )

        core_tail = bool(core_dict.get("end_is_stream_tail"))
        handle_tail = bool(handle_dict.get("end_is_stream_tail"))
        if core_tail and not (handle_tail and handle_end == core_end):
            raise ReelsContractError("stream-tail core refinement requires matching stream-tail handle")
        if self.end_is_stream_tail is not handle_tail:
            raise ReelsContractError(
                "end_is_stream_tail must match handle_refinement['end_is_stream_tail']"
            )

        if not isinstance(self.uncertainty, (tuple, list)):
            raise TypeError("uncertainty must be a sequence of mappings")
        thawed_uncertainty = thaw_value(self.uncertainty)
        handle_uncertainty = handle_dict.get("uncertainty") or []

        if self.end_is_stream_tail:
            if self.end_boundary_evidence not in TAIL_END_BOUNDARY_EVIDENCE_VALUES:
                raise ReelsContractError(
                    f"stream tail end_boundary_evidence must be in {TAIL_END_BOUNDARY_EVIDENCE_VALUES}"
                )
            if self.interval_end_state != "DERIVED_NOT_OBSERVED":
                raise ReelsContractError("stream tail interval_end_state must be 'DERIVED_NOT_OBSERVED'")
            if self.last_frame_extent_state != "UNCERTAIN":
                raise ReelsContractError("stream tail last_frame_extent_state must be 'UNCERTAIN'")
            _require_non_empty_str(self.tail_derivation, "tail_derivation")
            if self.tail_handle_clipped_reason is not None:
                raise ReelsContractError("stream tail cannot carry tail_handle_clipped_reason")
            if not handle_uncertainty or thawed_uncertainty != handle_uncertainty:
                raise ReelsContractError(
                    "stream tail uncertainty must preserve Gate-3 handle_refinement uncertainty verbatim"
                )
            boundaries = {
                (item.get("boundary"), item.get("state"))
                for item in thawed_uncertainty
                if isinstance(item, Mapping)
            }
            if (
                ("interval_end", "DERIVED_NOT_OBSERVED") not in boundaries
                or ("last_frame_extent", "UNCERTAIN") not in boundaries
            ):
                raise ReelsContractError(
                    "stream tail uncertainty must record interval_end=DERIVED_NOT_OBSERVED and last_frame_extent=UNCERTAIN"
                )
            interval_end_entries = [
                item
                for item in thawed_uncertainty
                if isinstance(item, Mapping)
                and item.get("boundary") == "interval_end"
                and item.get("state") == "DERIVED_NOT_OBSERVED"
            ]
            if len(interval_end_entries) != 1:
                raise ReelsContractError(
                    "stream tail uncertainty must contain a unique interval_end DERIVED_NOT_OBSERVED entry"
                )
            expected_derivation = interval_end_entries[0].get("derivation")
            _require_non_empty_str(
                expected_derivation,
                "handle_refinement.uncertainty[interval_end].derivation",
            )
            if self.tail_derivation != expected_derivation:
                raise ReelsContractError(
                    f"tail_derivation ({self.tail_derivation!r}) must match handle_refinement uncertainty derivation ({expected_derivation!r})"
                )
        else:
            if self.end_boundary_evidence != "OBSERVED_NEXT_FRAME_PTS":
                raise ReelsContractError(
                    "interior end_boundary_evidence must be 'OBSERVED_NEXT_FRAME_PTS'"
                )
            if self.interval_end_state != "OBSERVED":
                raise ReelsContractError("interior interval_end_state must be 'OBSERVED'")
            if self.last_frame_extent_state != "OBSERVED":
                raise ReelsContractError("interior last_frame_extent_state must be 'OBSERVED'")
            if self.tail_derivation is not None:
                raise ReelsContractError("interior clip must have tail_derivation=None")
            if self.tail_handle_clipped_reason not in (None, TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL):
                raise ReelsContractError(
                    f"invalid tail_handle_clipped_reason: {self.tail_handle_clipped_reason!r}"
                )
            if thawed_uncertainty != handle_uncertainty or len(thawed_uncertainty) != 0:
                raise ReelsContractError("interior clip uncertainty must be empty")

        object.__setattr__(self, "core_refinement", freeze_value(core_dict))
        object.__setattr__(self, "handle_refinement", freeze_value(handle_dict))
        object.__setattr__(self, "uncertainty", freeze_value(thawed_uncertainty))

        computed = canonical_json_digest(self._digest_payload())
        if not self.clip_digest:
            object.__setattr__(self, "clip_digest", computed)
        else:
            _require_sha256(self.clip_digest, "clip_digest")
            if self.clip_digest != computed:
                raise ReelsContractError("clip_digest does not match canonical payload")

    @property
    def source_timebase_num(self) -> int:
        return int(self.core_refinement["time_base"]["num"])

    @property
    def source_timebase_den(self) -> int:
        return int(self.core_refinement["time_base"]["den"])

    @property
    def core_start_pts(self) -> int:
        return int(self.core_refinement["start_ticks"])

    @property
    def core_end_pts(self) -> int:
        return int(self.core_refinement["end_ticks"])

    @property
    def handle_start_pts(self) -> int:
        return int(self.handle_refinement["start_ticks"])

    @property
    def handle_end_pts(self) -> int:
        return int(self.handle_refinement["end_ticks"])

    def core_refinement_dict(self) -> dict[str, Any]:
        return thaw_value(self.core_refinement)

    def handle_refinement_dict(self) -> dict[str, Any]:
        return thaw_value(self.handle_refinement)

    def _digest_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "clip_id": self.clip_id,
            "occurrence_binding": self.occurrence_binding.to_record(),
            "core_refinement": thaw_value(self.core_refinement),
            "handle_refinement": thaw_value(self.handle_refinement),
            "end_is_stream_tail": self.end_is_stream_tail,
            "end_boundary_evidence": self.end_boundary_evidence,
            "interval_end_state": self.interval_end_state,
            "last_frame_extent_state": self.last_frame_extent_state,
            "tail_derivation": self.tail_derivation,
            "tail_handle_clipped_reason": self.tail_handle_clipped_reason,
            "uncertainty": thaw_value(self.uncertainty),
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
        }

    def to_record(self) -> dict[str, Any]:
        record = self._digest_payload()
        record["clip_digest"] = self.clip_digest
        return record

    def digest(self) -> str:
        return self.clip_digest

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> MeasuredClipWithHandles:
        if not isinstance(record, Mapping):
            raise TypeError("MeasuredClipWithHandles record must be a Mapping")
        if set(record.keys()) != set(_MEASURED_CLIP_WITH_HANDLES_FIELDS):
            raise ReelsContractError("MeasuredClipWithHandles record keys mismatch")
        clip_digest = _require_record_digest(record["clip_digest"], "clip_digest")
        uncertainty_raw = record["uncertainty"]
        if not isinstance(uncertainty_raw, (list, tuple)):
            raise TypeError("uncertainty must be a sequence of mappings")
        return cls(
            clip_id=record["clip_id"],
            occurrence_binding=OccurrenceStreamBinding.from_record(record["occurrence_binding"]),
            core_refinement=record["core_refinement"],
            handle_refinement=record["handle_refinement"],
            end_is_stream_tail=record["end_is_stream_tail"],
            end_boundary_evidence=record["end_boundary_evidence"],
            interval_end_state=record["interval_end_state"],
            last_frame_extent_state=record["last_frame_extent_state"],
            tail_derivation=record["tail_derivation"],
            tail_handle_clipped_reason=record["tail_handle_clipped_reason"],
            uncertainty=tuple(uncertainty_raw),
            evidence_class=record["evidence_class"],
            binding_eligible=record["binding_eligible"],
            schema_version=record["schema_version"],
            clip_digest=clip_digest,
        )


# ---------------------------------------------------------------------------
# Contract 3: ProposalClipPlacement, ReelsProposalVariant, ReelsProposalSet
# ---------------------------------------------------------------------------


_PROPOSAL_CLIP_PLACEMENT_FIELDS = (
    "schema_version",
    "placement_id",
    "clip_id",
    "occurrence_id",
    "revision_id",
    "source_path",
    "source_sha256",
    "selected_stream_index",
    "core_refinement_id",
    "core_evidence_digest",
    "handle_refinement_id",
    "handle_evidence_digest",
    "source_timebase_num",
    "source_timebase_den",
    "source_core_start_pts",
    "source_core_end_pts",
    "source_handle_start_pts",
    "source_handle_end_pts",
    "active_source_start_pts",
    "active_source_end_pts",
    "track",
    "order_index",
    "timeline_start_ticks",
    "timeline_end_ticks",
    "timeline_timebase_num",
    "timeline_timebase_den",
    "playback_speed",
    "transition",
    "endpoint_semantics",
    "evidence_class",
    "binding_eligible",
    "export_eligible",
)


@dataclass(frozen=True)
class ProposalClipPlacement:
    """Nonbinding clip placement keeping source-native PTS separate from destination timeline ticks."""

    placement_id: str
    clip_id: str
    occurrence_id: str
    revision_id: str
    source_path: str
    source_sha256: str
    selected_stream_index: int
    core_refinement_id: str
    core_evidence_digest: str
    handle_refinement_id: str
    handle_evidence_digest: str
    source_timebase_num: int
    source_timebase_den: int
    source_core_start_pts: int
    source_core_end_pts: int
    source_handle_start_pts: int
    source_handle_end_pts: int
    active_source_start_pts: int
    active_source_end_pts: int
    track: str
    order_index: int
    timeline_start_ticks: int
    timeline_end_ticks: int
    timeline_timebase_num: int
    timeline_timebase_den: int
    playback_speed: str = "1.0"
    transition: str = "HARD_CUT"
    endpoint_semantics: str = "half_open"
    evidence_class: Literal["EDITORIAL_INFERENCE"] = "EDITORIAL_INFERENCE"
    binding_eligible: Literal[False] = False
    export_eligible: Literal[False] = False
    schema_version: str = PROPOSAL_CLIP_PLACEMENT_SCHEMA

    def __post_init__(self) -> None:
        if self.schema_version != PROPOSAL_CLIP_PLACEMENT_SCHEMA:
            raise ReelsContractError(f"schema_version must equal {PROPOSAL_CLIP_PLACEMENT_SCHEMA!r}")
        for name in (
            "placement_id",
            "clip_id",
            "occurrence_id",
            "revision_id",
            "source_path",
            "core_refinement_id",
            "handle_refinement_id",
            "track",
        ):
            _require_non_empty_str(getattr(self, name), name)
        if "\x00" in self.source_path:
            raise ReelsContractError("source_path must not contain NUL bytes")

        if _is_64_hex(self.occurrence_id) or _is_64_hex(self.revision_id):
            raise ReelsContractError("occurrence_id and revision_id must not be 64-hex digests")
        if self.occurrence_id == self.revision_id:
            raise ReelsContractError("Erratum B: occurrence_id must never equal revision_id")

        _require_sha256(self.source_sha256, "source_sha256")
        _require_sha256(self.core_evidence_digest, "core_evidence_digest")
        _require_sha256(self.handle_evidence_digest, "handle_evidence_digest")

        _require_exact_int(self.selected_stream_index, "selected_stream_index", minimum=0)
        _require_exact_int(self.source_timebase_num, "source_timebase_num", minimum=1)
        _require_exact_int(self.source_timebase_den, "source_timebase_den", minimum=1)
        _require_exact_int(self.timeline_timebase_num, "timeline_timebase_num", minimum=1)
        _require_exact_int(self.timeline_timebase_den, "timeline_timebase_den", minimum=1)
        _require_exact_int(self.source_core_start_pts, "source_core_start_pts")
        _require_exact_int(self.source_core_end_pts, "source_core_end_pts")
        _require_exact_int(self.source_handle_start_pts, "source_handle_start_pts")
        _require_exact_int(self.source_handle_end_pts, "source_handle_end_pts")
        _require_exact_int(self.active_source_start_pts, "active_source_start_pts")
        _require_exact_int(self.active_source_end_pts, "active_source_end_pts")
        _require_exact_int(self.order_index, "order_index", minimum=0)
        _require_exact_int(self.timeline_start_ticks, "timeline_start_ticks", minimum=0)
        _require_exact_int(self.timeline_end_ticks, "timeline_end_ticks", minimum=1)

        if not (
            self.source_handle_start_pts
            <= self.source_core_start_pts
            < self.source_core_end_pts
            <= self.source_handle_end_pts
        ):
            raise ReelsContractError("source handle span must cover source core span")
        if not (
            self.source_handle_start_pts
            <= self.active_source_start_pts
            < self.active_source_end_pts
            <= self.source_handle_end_pts
        ):
            raise ReelsContractError("active source span must lie within handle span")
        if self.timeline_end_ticks <= self.timeline_start_ticks:
            raise ReelsContractError("timeline_end_ticks must be > timeline_start_ticks")

        if self.playback_speed != "1.0":
            raise ReelsContractError("playback_speed must be '1.0'")
        if self.transition != "HARD_CUT":
            raise ReelsContractError("transition must be 'HARD_CUT'")
        if self.endpoint_semantics != "half_open":
            raise ReelsContractError("endpoint_semantics must be 'half_open'")
        if self.evidence_class != "EDITORIAL_INFERENCE":
            raise ReelsContractError("ProposalClipPlacement evidence_class must be 'EDITORIAL_INFERENCE'")
        if self.binding_eligible is not False:
            raise ReelsContractError("ProposalClipPlacement binding_eligible must be False")
        if self.export_eligible is not False:
            raise ReelsContractError("ProposalClipPlacement export_eligible must be False")

        if self.source_duration_rational() != self.timeline_duration_rational():
            raise ReelsContractError(
                "exact rational duration mismatch between active source span and timeline placement"
            )

    def source_duration_rational(self) -> Fraction:
        return Fraction(
            (self.active_source_end_pts - self.active_source_start_pts) * self.source_timebase_num,
            self.source_timebase_den,
        )

    def timeline_duration_rational(self) -> Fraction:
        return Fraction(
            (self.timeline_end_ticks - self.timeline_start_ticks) * self.timeline_timebase_num,
            self.timeline_timebase_den,
        )

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "placement_id": self.placement_id,
            "clip_id": self.clip_id,
            "occurrence_id": self.occurrence_id,
            "revision_id": self.revision_id,
            "source_path": self.source_path,
            "source_sha256": self.source_sha256,
            "selected_stream_index": self.selected_stream_index,
            "core_refinement_id": self.core_refinement_id,
            "core_evidence_digest": self.core_evidence_digest,
            "handle_refinement_id": self.handle_refinement_id,
            "handle_evidence_digest": self.handle_evidence_digest,
            "source_timebase_num": self.source_timebase_num,
            "source_timebase_den": self.source_timebase_den,
            "source_core_start_pts": self.source_core_start_pts,
            "source_core_end_pts": self.source_core_end_pts,
            "source_handle_start_pts": self.source_handle_start_pts,
            "source_handle_end_pts": self.source_handle_end_pts,
            "active_source_start_pts": self.active_source_start_pts,
            "active_source_end_pts": self.active_source_end_pts,
            "track": self.track,
            "order_index": self.order_index,
            "timeline_start_ticks": self.timeline_start_ticks,
            "timeline_end_ticks": self.timeline_end_ticks,
            "timeline_timebase_num": self.timeline_timebase_num,
            "timeline_timebase_den": self.timeline_timebase_den,
            "playback_speed": self.playback_speed,
            "transition": self.transition,
            "endpoint_semantics": self.endpoint_semantics,
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
            "export_eligible": self.export_eligible,
        }

    def digest(self) -> str:
        return canonical_json_digest(self.to_record())

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ProposalClipPlacement:
        if not isinstance(record, Mapping):
            raise TypeError("ProposalClipPlacement record must be a Mapping")
        if set(record.keys()) != set(_PROPOSAL_CLIP_PLACEMENT_FIELDS):
            raise ReelsContractError("ProposalClipPlacement record keys mismatch")
        return cls(
            placement_id=record["placement_id"],
            clip_id=record["clip_id"],
            occurrence_id=record["occurrence_id"],
            revision_id=record["revision_id"],
            source_path=record["source_path"],
            source_sha256=record["source_sha256"],
            selected_stream_index=record["selected_stream_index"],
            core_refinement_id=record["core_refinement_id"],
            core_evidence_digest=record["core_evidence_digest"],
            handle_refinement_id=record["handle_refinement_id"],
            handle_evidence_digest=record["handle_evidence_digest"],
            source_timebase_num=record["source_timebase_num"],
            source_timebase_den=record["source_timebase_den"],
            source_core_start_pts=record["source_core_start_pts"],
            source_core_end_pts=record["source_core_end_pts"],
            source_handle_start_pts=record["source_handle_start_pts"],
            source_handle_end_pts=record["source_handle_end_pts"],
            active_source_start_pts=record["active_source_start_pts"],
            active_source_end_pts=record["active_source_end_pts"],
            track=record["track"],
            order_index=record["order_index"],
            timeline_start_ticks=record["timeline_start_ticks"],
            timeline_end_ticks=record["timeline_end_ticks"],
            timeline_timebase_num=record["timeline_timebase_num"],
            timeline_timebase_den=record["timeline_timebase_den"],
            playback_speed=record["playback_speed"],
            transition=record["transition"],
            endpoint_semantics=record["endpoint_semantics"],
            evidence_class=record["evidence_class"],
            binding_eligible=record["binding_eligible"],
            export_eligible=record["export_eligible"],
            schema_version=record["schema_version"],
        )

    @classmethod
    def from_measured_clip(
        cls,
        clip: MeasuredClipWithHandles,
        *,
        placement_id: str,
        track: str,
        order_index: int,
        timeline_start_ticks: int,
        timeline_timebase_num: int,
        timeline_timebase_den: int,
        active_source_start_pts: int | None = None,
        active_source_end_pts: int | None = None,
    ) -> ProposalClipPlacement:
        if not isinstance(clip, MeasuredClipWithHandles):
            raise TypeError("clip must be MeasuredClipWithHandles")
        occurrence_id, stream_idx = clip.occurrence_binding.require_verified_attribution()
        src_start = clip.core_start_pts if active_source_start_pts is None else active_source_start_pts
        src_end = clip.core_end_pts if active_source_end_pts is None else active_source_end_pts
        tl_num = _require_exact_int(timeline_timebase_num, "timeline_timebase_num", minimum=1)
        tl_den = _require_exact_int(timeline_timebase_den, "timeline_timebase_den", minimum=1)
        tl_start = _require_exact_int(timeline_start_ticks, "timeline_start_ticks", minimum=0)
        tl_frac = Fraction(tl_num, tl_den)
        if tl_frac.numerator != 1:
            raise ReelsContractError("timeline_timebase must reduce to 1/R_tl")
        duration_ticks = source_duration_to_timeline_ticks(
            src_start,
            src_end,
            clip.source_timebase_num,
            clip.source_timebase_den,
            tl_frac.denominator,
        )
        return cls(
            placement_id=placement_id,
            clip_id=clip.clip_id,
            occurrence_id=occurrence_id,
            revision_id=clip.occurrence_binding.revision_id,
            source_path=clip.occurrence_binding.source_path,
            source_sha256=clip.occurrence_binding.source_sha256,
            selected_stream_index=stream_idx,
            core_refinement_id=str(clip.core_refinement["refinement_id"]),
            core_evidence_digest=str(clip.core_refinement["evidence_digest"]),
            handle_refinement_id=str(clip.handle_refinement["refinement_id"]),
            handle_evidence_digest=str(clip.handle_refinement["evidence_digest"]),
            source_timebase_num=clip.source_timebase_num,
            source_timebase_den=clip.source_timebase_den,
            source_core_start_pts=clip.core_start_pts,
            source_core_end_pts=clip.core_end_pts,
            source_handle_start_pts=clip.handle_start_pts,
            source_handle_end_pts=clip.handle_end_pts,
            active_source_start_pts=src_start,
            active_source_end_pts=src_end,
            track=track,
            order_index=order_index,
            timeline_start_ticks=tl_start,
            timeline_end_ticks=tl_start + duration_ticks,
            timeline_timebase_num=tl_num,
            timeline_timebase_den=tl_den,
        )


def _validate_placements_with_gate3(
    timeline_domain_id: str,
    timeline_timebase_num: int,
    timeline_timebase_den: int,
    placements: tuple[ProposalClipPlacement, ...],
) -> None:
    domain = TimelineDomain(
        timeline_domain_id,
        TimeBase(timeline_timebase_num, timeline_timebase_den),
    )
    domain_rec = {
        "domain_id": domain.domain_id,
        "time_base": {"num": domain.time_base.num, "den": domain.time_base.den},
    }
    placement_records = [
        {
            "track": p.track,
            "timeline_start_ticks": p.timeline_start_ticks,
            "timeline_end_ticks": p.timeline_end_ticks,
            "timeline_domain": domain_rec,
        }
        for p in placements
    ]
    validate_placement_set(placement_records)


def _validate_positive_target_duration(value: int | Rational) -> int | Rational:
    if isinstance(value, bool):
        raise TypeError("target_duration_seconds must not be bool")
    if isinstance(value, int):
        if value <= 0:
            raise ReelsContractError("target_duration_seconds must be positive")
        return value
    if isinstance(value, Rational):
        if value.numerator <= 0:
            raise ReelsContractError("target_duration_seconds must be positive")
        return value
    raise TypeError("target_duration_seconds must be int or gate3.rational.Rational")


def _rational_from_record(value: Any, name: str) -> Rational:
    if not isinstance(value, Mapping) or set(value.keys()) != {"numerator", "denominator"}:
        raise ReelsContractError(f"{name} must be a Rational mapping with numerator/denominator")
    num = _require_exact_int(value["numerator"], f"{name}.numerator")
    den = _require_exact_int(value["denominator"], f"{name}.denominator", minimum=1)
    return Rational(num, den)


_REELS_PROPOSAL_VARIANT_FIELDS = (
    "schema_version",
    "variant_id",
    "variant_index",
    "strategy_name",
    "target_duration_seconds",
    "actual_duration",
    "timeline_domain_id",
    "timeline_timebase_num",
    "timeline_timebase_den",
    "placements",
    "seed",
    "diversity_metadata",
    "pinned_clip_digests",
    "distinct_occurrence_count",
    "proposal_status",
    "evidence_class",
    "binding_eligible",
    "export_eligible",
    "human_approval_required",
    "variant_digest",
)


@dataclass(frozen=True)
class ReelsProposalVariant:
    """One nonbinding Reels rough-cut proposal variant."""

    variant_id: str
    variant_index: int
    strategy_name: str
    target_duration_seconds: int | Rational
    actual_duration: Rational
    timeline_domain_id: str
    timeline_timebase_num: int
    timeline_timebase_den: int
    placements: tuple[ProposalClipPlacement, ...]
    seed: int
    diversity_metadata: Mapping[str, Any]
    pinned_clip_digests: tuple[str, ...]
    distinct_occurrence_count: int
    proposal_status: Literal["PROPOSAL"] = "PROPOSAL"
    evidence_class: Literal["EDITORIAL_INFERENCE"] = "EDITORIAL_INFERENCE"
    binding_eligible: Literal[False] = False
    export_eligible: Literal[False] = False
    human_approval_required: bool = True
    schema_version: str = REELS_PROPOSAL_VARIANT_SCHEMA
    variant_digest: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != REELS_PROPOSAL_VARIANT_SCHEMA:
            raise ReelsContractError(f"schema_version must equal {REELS_PROPOSAL_VARIANT_SCHEMA!r}")
        _require_non_empty_str(self.variant_id, "variant_id")
        _require_exact_int(self.variant_index, "variant_index", minimum=0)
        _require_non_empty_str(self.strategy_name, "strategy_name")
        _validate_positive_target_duration(self.target_duration_seconds)
        if not isinstance(self.actual_duration, Rational) or self.actual_duration.numerator <= 0:
            raise ReelsContractError("actual_duration must be positive gate3.rational.Rational")
        _require_non_empty_str(self.timeline_domain_id, "timeline_domain_id")
        _require_exact_int(self.timeline_timebase_num, "timeline_timebase_num", minimum=1)
        _require_exact_int(self.timeline_timebase_den, "timeline_timebase_den", minimum=1)
        _require_exact_int(self.seed, "seed")
        _require_exact_int(self.distinct_occurrence_count, "distinct_occurrence_count", minimum=1)

        if self.proposal_status != "PROPOSAL":
            raise ReelsContractError("proposal_status must be 'PROPOSAL'")
        if self.evidence_class != "EDITORIAL_INFERENCE":
            raise ReelsContractError("evidence_class must be 'EDITORIAL_INFERENCE'")
        if self.binding_eligible is not False:
            raise ReelsContractError("ReelsProposalVariant binding_eligible must be False")
        if self.export_eligible is not False:
            raise ReelsContractError("ReelsProposalVariant export_eligible must be False")
        if self.human_approval_required is not True:
            raise ReelsContractError("human_approval_required must be True")

        if not isinstance(self.placements, tuple) or not self.placements:
            raise ReelsContractError("placements must be a non-empty tuple of ProposalClipPlacement")
        if any(not isinstance(p, ProposalClipPlacement) for p in self.placements):
            raise TypeError("all placements must be ProposalClipPlacement")
        if len({p.placement_id for p in self.placements}) != len(self.placements):
            raise ReelsContractError("duplicate placement_id inside ReelsProposalVariant")

        expected_r_tl = shared_timeline_rate(
            [(p.source_timebase_num, p.source_timebase_den) for p in self.placements]
        )
        if self.timeline_timebase_num != 1 or self.timeline_timebase_den != expected_r_tl:
            raise ReelsContractError(
                f"timeline timebase must be 1/{expected_r_tl}, got {self.timeline_timebase_num}/{self.timeline_timebase_den}"
            )
        for p in self.placements:
            if (p.timeline_timebase_num, p.timeline_timebase_den) != (
                self.timeline_timebase_num,
                self.timeline_timebase_den,
            ):
                raise ReelsContractError(TIMEBASE_MISMATCH)

        # Enforce same-track monotonic order_index and non-overlap via Gate-3
        by_track: dict[str, list[ProposalClipPlacement]] = {}
        for p in self.placements:
            by_track.setdefault(p.track, []).append(p)
        for track_items in by_track.values():
            ordered = sorted(track_items, key=lambda item: item.timeline_start_ticks)
            for prev, nxt in zip(ordered, ordered[1:]):
                if nxt.order_index <= prev.order_index:
                    raise ReelsContractError("same-track order_index must strictly increase with timeline_start_ticks")
        _validate_placements_with_gate3(
            self.timeline_domain_id,
            self.timeline_timebase_num,
            self.timeline_timebase_den,
            self.placements,
        )

        expected_duration = sum(
            (p.timeline_duration_rational() for p in self.placements),
            Fraction(0, 1),
        )
        if self.actual_duration != Rational(expected_duration.numerator, expected_duration.denominator):
            raise ReelsContractError("actual_duration must match exact rational sum of placement durations")

        expected_occ_count = len({p.occurrence_id for p in self.placements})
        if self.distinct_occurrence_count != expected_occ_count:
            raise ReelsContractError(
                f"distinct_occurrence_count ({self.distinct_occurrence_count}) != {expected_occ_count}"
            )

        if not isinstance(self.pinned_clip_digests, tuple) or not self.pinned_clip_digests:
            raise ReelsContractError("pinned_clip_digests must be a non-empty tuple of SHA-256 digests")
        for d in self.pinned_clip_digests:
            _require_sha256(d, "pinned_clip_digests[]")

        if not isinstance(self.diversity_metadata, Mapping):
            raise TypeError("diversity_metadata must be a Mapping")
        object.__setattr__(self, "diversity_metadata", freeze_value(self.diversity_metadata))

        computed = canonical_json_digest(self._digest_payload())
        if not self.variant_digest:
            object.__setattr__(self, "variant_digest", computed)
        else:
            _require_sha256(self.variant_digest, "variant_digest")
            if self.variant_digest != computed:
                raise ReelsContractError("variant_digest does not match canonical payload")

    def structural_signature(self) -> tuple[tuple[Any, ...], ...]:
        """Material cut signature used to reject label-only variant clones."""
        ordered = sorted(
            self.placements,
            key=lambda p: (
                p.track,
                p.timeline_start_ticks,
                p.order_index,
                p.timeline_end_ticks,
                p.occurrence_id,
                p.core_refinement_id,
            ),
        )
        return tuple(
            (
                p.occurrence_id,
                p.core_refinement_id,
                p.active_source_start_pts,
                p.active_source_end_pts,
                p.track,
                p.order_index,
                p.timeline_start_ticks,
                p.timeline_end_ticks,
            )
            for p in ordered
        )

    def _digest_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "variant_id": self.variant_id,
            "variant_index": self.variant_index,
            "strategy_name": self.strategy_name,
            "target_duration_seconds": canonicalize_for_json(self.target_duration_seconds),
            "actual_duration": canonicalize_for_json(self.actual_duration),
            "timeline_domain_id": self.timeline_domain_id,
            "timeline_timebase_num": self.timeline_timebase_num,
            "timeline_timebase_den": self.timeline_timebase_den,
            "placements": [p.to_record() for p in self.placements],
            "seed": self.seed,
            "diversity_metadata": thaw_value(self.diversity_metadata),
            "pinned_clip_digests": list(self.pinned_clip_digests),
            "distinct_occurrence_count": self.distinct_occurrence_count,
            "proposal_status": self.proposal_status,
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
            "export_eligible": self.export_eligible,
            "human_approval_required": self.human_approval_required,
        }

    def to_record(self) -> dict[str, Any]:
        record = self._digest_payload()
        record["variant_digest"] = self.variant_digest
        return record

    def digest(self) -> str:
        return self.variant_digest

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ReelsProposalVariant:
        if not isinstance(record, Mapping):
            raise TypeError("ReelsProposalVariant record must be a Mapping")
        if set(record.keys()) != set(_REELS_PROPOSAL_VARIANT_FIELDS):
            raise ReelsContractError("ReelsProposalVariant record keys mismatch")
        variant_digest = _require_record_digest(record["variant_digest"], "variant_digest")
        placements_raw = record["placements"]
        if not isinstance(placements_raw, (list, tuple)):
            raise TypeError("placements must be a sequence")
        pinned_raw = record["pinned_clip_digests"]
        if not isinstance(pinned_raw, (list, tuple)):
            raise TypeError("pinned_clip_digests must be a sequence")
        raw_target = record["target_duration_seconds"]
        if isinstance(raw_target, bool):
            raise TypeError("target_duration_seconds must not be bool")
        if isinstance(raw_target, int):
            target_dur: int | Rational = raw_target
        elif isinstance(raw_target, Mapping):
            target_dur = _rational_from_record(raw_target, "target_duration_seconds")
        else:
            raise ReelsContractError("target_duration_seconds must be int or Rational mapping")
        actual_dur = _rational_from_record(record["actual_duration"], "actual_duration")
        return cls(
            variant_id=record["variant_id"],
            variant_index=record["variant_index"],
            strategy_name=record["strategy_name"],
            target_duration_seconds=target_dur,
            actual_duration=actual_dur,
            timeline_domain_id=record["timeline_domain_id"],
            timeline_timebase_num=record["timeline_timebase_num"],
            timeline_timebase_den=record["timeline_timebase_den"],
            placements=tuple(ProposalClipPlacement.from_record(p) for p in placements_raw),
            seed=record["seed"],
            diversity_metadata=record["diversity_metadata"],
            pinned_clip_digests=tuple(pinned_raw),
            distinct_occurrence_count=record["distinct_occurrence_count"],
            proposal_status=record["proposal_status"],
            evidence_class=record["evidence_class"],
            binding_eligible=record["binding_eligible"],
            export_eligible=record["export_eligible"],
            human_approval_required=record["human_approval_required"],
            schema_version=record["schema_version"],
            variant_digest=variant_digest,
        )


_REELS_PROPOSAL_SET_FIELDS = (
    "schema_version",
    "proposal_set_id",
    "query",
    "seed",
    "requested_variant_count",
    "status",
    "variants",
    "refusal_reason",
    "pinned_input_clip_digests",
    "evidence_class",
    "binding_eligible",
    "export_eligible",
    "proposal_set_digest",
)


@dataclass(frozen=True)
class ReelsProposalSet:
    """Versioned nonbinding set of materially distinct Reels proposal variants."""

    proposal_set_id: str
    query: str
    seed: int
    requested_variant_count: int
    status: Literal["PROPOSAL", "INSUFFICIENT_DIVERSITY"]
    variants: tuple[ReelsProposalVariant, ...] = ()
    refusal_reason: str | None = None
    pinned_input_clip_digests: tuple[str, ...] = ()
    evidence_class: Literal["EDITORIAL_INFERENCE"] = "EDITORIAL_INFERENCE"
    binding_eligible: Literal[False] = False
    export_eligible: Literal[False] = False
    schema_version: str = REELS_PROPOSAL_SET_SCHEMA
    proposal_set_digest: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != REELS_PROPOSAL_SET_SCHEMA:
            raise ReelsContractError(f"schema_version must equal {REELS_PROPOSAL_SET_SCHEMA!r}")
        _require_non_empty_str(self.proposal_set_id, "proposal_set_id")
        _require_non_empty_str(self.query, "query")
        _require_exact_int(self.seed, "seed")
        _require_exact_int(self.requested_variant_count, "requested_variant_count", minimum=1)
        if self.status not in PROPOSAL_SET_STATUSES:
            raise ReelsContractError(f"invalid proposal set status: {self.status!r}")
        if self.evidence_class != "EDITORIAL_INFERENCE":
            raise ReelsContractError("ReelsProposalSet evidence_class must be 'EDITORIAL_INFERENCE'")
        if self.binding_eligible is not False:
            raise ReelsContractError("ReelsProposalSet binding_eligible must be False")
        if self.export_eligible is not False:
            raise ReelsContractError("ReelsProposalSet export_eligible must be False")

        if not isinstance(self.variants, tuple):
            raise TypeError("variants must be a tuple of ReelsProposalVariant")
        if any(not isinstance(v, ReelsProposalVariant) for v in self.variants):
            raise TypeError("all items in variants must be ReelsProposalVariant")
        if len({v.variant_id for v in self.variants}) != len(self.variants):
            raise ReelsContractError("duplicate variant_id in ReelsProposalSet")
        if len({v.variant_index for v in self.variants}) != len(self.variants):
            raise ReelsContractError("duplicate variant_index in ReelsProposalSet")

        if not isinstance(self.pinned_input_clip_digests, tuple):
            raise TypeError("pinned_input_clip_digests must be a tuple")
        for d in self.pinned_input_clip_digests:
            _require_sha256(d, "pinned_input_clip_digests[]")

        if self.status == "PROPOSAL":
            if self.refusal_reason is not None:
                raise ReelsContractError("PROPOSAL status must have refusal_reason=None")
            if len(self.variants) != self.requested_variant_count:
                raise ReelsContractError(
                    f"PROPOSAL status requires {self.requested_variant_count} variants, got {len(self.variants)}"
                )
            signatures = [v.structural_signature() for v in self.variants]
            if len(set(signatures)) != len(signatures):
                raise ReelsContractError(INSUFFICIENT_DIVERSITY)
            declared_sigs = [
                v.diversity_metadata.get("structural_signature")
                for v in self.variants
                if "structural_signature" in v.diversity_metadata
            ]
            if declared_sigs and len(set(canonical_json_bytes_for(s) for s in declared_sigs)) != len(declared_sigs):
                raise ReelsContractError(INSUFFICIENT_DIVERSITY)
        else:
            if self.refusal_reason != INSUFFICIENT_DIVERSITY:
                raise ReelsContractError(
                    f"INSUFFICIENT_DIVERSITY status requires refusal_reason={INSUFFICIENT_DIVERSITY!r}"
                )
            if len(self.variants) >= self.requested_variant_count:
                raise ReelsContractError(
                    "INSUFFICIENT_DIVERSITY status cannot hold >= requested_variant_count variants"
                )

        computed = canonical_json_digest(self._digest_payload())
        if not self.proposal_set_digest:
            object.__setattr__(self, "proposal_set_digest", computed)
        else:
            _require_sha256(self.proposal_set_digest, "proposal_set_digest")
            if self.proposal_set_digest != computed:
                raise ReelsContractError("proposal_set_digest does not match canonical payload")

    def _digest_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "proposal_set_id": self.proposal_set_id,
            "query": self.query,
            "seed": self.seed,
            "requested_variant_count": self.requested_variant_count,
            "status": self.status,
            "variants": [v.to_record() for v in self.variants],
            "refusal_reason": self.refusal_reason,
            "pinned_input_clip_digests": list(self.pinned_input_clip_digests),
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
            "export_eligible": self.export_eligible,
        }

    def to_record(self) -> dict[str, Any]:
        record = self._digest_payload()
        record["proposal_set_digest"] = self.proposal_set_digest
        return record

    def digest(self) -> str:
        return self.proposal_set_digest

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ReelsProposalSet:
        if not isinstance(record, Mapping):
            raise TypeError("ReelsProposalSet record must be a Mapping")
        if set(record.keys()) != set(_REELS_PROPOSAL_SET_FIELDS):
            raise ReelsContractError("ReelsProposalSet record keys mismatch")
        proposal_set_digest = _require_record_digest(
            record["proposal_set_digest"], "proposal_set_digest"
        )
        variants_raw = record["variants"]
        if not isinstance(variants_raw, (list, tuple)):
            raise TypeError("variants must be a sequence")
        pinned_raw = record["pinned_input_clip_digests"]
        if not isinstance(pinned_raw, (list, tuple)):
            raise TypeError("pinned_input_clip_digests must be a sequence")
        return cls(
            proposal_set_id=record["proposal_set_id"],
            query=record["query"],
            seed=record["seed"],
            requested_variant_count=record["requested_variant_count"],
            status=record["status"],
            variants=tuple(ReelsProposalVariant.from_record(v) for v in variants_raw),
            refusal_reason=record["refusal_reason"],
            pinned_input_clip_digests=tuple(pinned_raw),
            evidence_class=record["evidence_class"],
            binding_eligible=record["binding_eligible"],
            export_eligible=record["export_eligible"],
            schema_version=record["schema_version"],
            proposal_set_digest=proposal_set_digest,
        )


# ---------------------------------------------------------------------------
# Gate-3 EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE") Bridge
# ---------------------------------------------------------------------------


def build_synthetic_edit_plan_from_variant(
    variant: ReelsProposalVariant,
    *,
    measured_clips: Sequence[MeasuredClipWithHandles],
    decisions: Sequence[EditorialDecision] | Mapping[str, EditorialDecision],
    plan_id: str,
    plan_revision: int = 1,
    prior_revision: EditPlanRevision | None = None,
) -> EditPlanRevision:
    """Bridge one ``ReelsProposalVariant`` to ``gate3.plan.EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")``."""
    if not isinstance(variant, ReelsProposalVariant):
        raise TypeError("variant must be ReelsProposalVariant")
    _require_non_empty_str(plan_id, "plan_id")
    _require_exact_int(plan_revision, "plan_revision", minimum=1)
    if prior_revision is not None:
        if not isinstance(prior_revision, EditPlanRevision):
            raise TypeError("prior_revision must be EditPlanRevision")
        if prior_revision.plan_scope != "SYNTHETIC_FIXTURE":
            raise ReelsContractError("prior_revision must have plan_scope='SYNTHETIC_FIXTURE'")
        if plan_revision != prior_revision.plan_revision + 1:
            raise ReelsContractError("plan_revision must equal prior_revision.plan_revision + 1")

    clips_by_ref_id: dict[str, MeasuredClipWithHandles] = {}
    for clip in measured_clips:
        if not isinstance(clip, MeasuredClipWithHandles):
            raise TypeError("measured_clips entries must be MeasuredClipWithHandles")
        rid = str(clip.core_refinement["refinement_id"])
        clips_by_ref_id[rid] = clip

    domain = TimelineDomain(
        variant.timeline_domain_id,
        TimeBase(variant.timeline_timebase_num, variant.timeline_timebase_den),
    )

    decisions_map: dict[str, EditorialDecision] = {}
    if isinstance(decisions, Mapping):
        for k, v in decisions.items():
            if not isinstance(v, EditorialDecision):
                raise TypeError("decisions values must be EditorialDecision")
            decisions_map[str(k)] = v
    else:
        decision_seq = list(decisions)
        unique_rids = list(dict.fromkeys(p.core_refinement_id for p in variant.placements))
        if len(decision_seq) == len(variant.placements):
            for p, d in zip(variant.placements, decision_seq):
                if not isinstance(d, EditorialDecision):
                    raise TypeError("decisions entries must be EditorialDecision")
                decisions_map[p.core_refinement_id] = d
        elif len(decision_seq) == len(unique_rids):
            for rid, d in zip(unique_rids, decision_seq):
                if not isinstance(d, EditorialDecision):
                    raise TypeError("decisions entries must be EditorialDecision")
                decisions_map[rid] = d
        else:
            raise ReelsContractError(
                "decisions sequence length must match placements or unique core_refinement_ids"
            )

    timeline_placements: list[TimelinePlacement] = []
    pinned_refinements: dict[str, dict[str, Any]] = {}
    pinned_decisions: dict[str, EditorialDecision] = {}
    pinned_evidence_digests: dict[str, str] = {}

    for placement in variant.placements:
        rid = placement.core_refinement_id
        clip = clips_by_ref_id.get(rid)
        if clip is None:
            raise ReelsContractError(f"missing MeasuredClipWithHandles for refinement_id={rid!r}")

        occ_id, stream_idx = clip.occurrence_binding.require_verified_attribution()
        if (
            clip.clip_id != placement.clip_id
            or occ_id != placement.occurrence_id
            or clip.occurrence_binding.revision_id != placement.revision_id
            or clip.occurrence_binding.source_path != placement.source_path
            or clip.occurrence_binding.source_sha256 != placement.source_sha256
            or stream_idx != placement.selected_stream_index
            or str(clip.core_refinement["evidence_digest"]) != placement.core_evidence_digest
            or str(clip.handle_refinement["refinement_id"]) != placement.handle_refinement_id
            or str(clip.handle_refinement["evidence_digest"]) != placement.handle_evidence_digest
            or clip.source_timebase_num != placement.source_timebase_num
            or clip.source_timebase_den != placement.source_timebase_den
            or clip.core_start_pts != placement.source_core_start_pts
            or clip.core_end_pts != placement.source_core_end_pts
            or clip.handle_start_pts != placement.source_handle_start_pts
            or clip.handle_end_pts != placement.source_handle_end_pts
            or placement.active_source_start_pts < clip.handle_start_pts
            or placement.active_source_end_pts > clip.handle_end_pts
        ):
            raise ReelsContractError(f"placement {placement.placement_id!r} mismatches MeasuredClipWithHandles")

        decision = decisions_map.get(rid)
        if not isinstance(decision, EditorialDecision):
            raise ReelsContractError(f"missing EditorialDecision for refinement_id={rid!r}")
        if decision.principal_kind != "SYNTHETIC_HUMAN" or decision.fixture_scope != "SYNTHETIC_FIXTURE":
            raise ReelsContractError(
                "SYNTHETIC_FIXTURE EditPlanRevision requires principal_kind='SYNTHETIC_HUMAN' and fixture_scope='SYNTHETIC_FIXTURE'"
            )
        if decision.decision_class != "ACCEPT":
            raise ReelsContractError("EditPlanRevision bridge requires decision_class='ACCEPT'")
        if decision.decided_on_refinement != rid:
            raise ReelsContractError("decision.decided_on_refinement must equal placement.core_refinement_id")
        if decision.decided_on_revision != plan_revision:
            raise ReelsContractError("decision.decided_on_revision must equal plan_revision")

        pinned_refinements[rid] = clip.core_refinement_dict()
        pinned_evidence_digests[rid] = str(clip.core_refinement["evidence_digest"])
        pinned_decisions[rid] = decision

        timeline_placements.append(
            TimelinePlacement(
                placement_id=placement.placement_id,
                plan_id=plan_id,
                plan_revision=plan_revision,
                source_interval_ref=rid,
                editorial_decision_ref=decision.decision_id,
                track=placement.track,
                order_index=placement.order_index,
                timeline_start_ticks=placement.timeline_start_ticks,
                timeline_end_ticks=placement.timeline_end_ticks,
                mapping_artifact_ref=(
                    f"rational-scale:{placement.source_timebase_num}/{placement.source_timebase_den}"
                    f"->{variant.timeline_timebase_num}/{variant.timeline_timebase_den}:{placement.placement_id}"
                ),
                timeline_domain=domain,
            )
        )

    source_revision_ids = list(dict.fromkeys(p.revision_id for p in variant.placements))
    if prior_revision is not None:
        plan = new_edit_plan_revision(
            prior_revision,
            placements=timeline_placements,
            pinned_refinements=pinned_refinements,
            pinned_decisions=pinned_decisions,
            source_revision_ids=source_revision_ids,
            pinned_evidence_digests=pinned_evidence_digests,
        )
    else:
        plan = EditPlanRevision(
            plan_id=plan_id,
            plan_revision=plan_revision,
            placements=timeline_placements,
            pinned_refinements=pinned_refinements,
            pinned_decisions=pinned_decisions,
            source_revision_ids=source_revision_ids,
            plan_scope="SYNTHETIC_FIXTURE",
            policy_decision_ref=None,
            pinned_evidence_digests=pinned_evidence_digests,
        )

    if plan.plan_scope != "SYNTHETIC_FIXTURE":
        raise ReelsContractError("bridged plan must have plan_scope='SYNTHETIC_FIXTURE'")
    if plan.real_authority_eligible is not False or plan.export_eligible is not False:
        raise ReelsContractError("bridged synthetic plan must never be real_authority_eligible or export_eligible")
    if plan.export_plan_structurally_valid is not True:
        raise ReelsContractError("bridged synthetic plan must have export_plan_structurally_valid=True")
    return plan


# ---------------------------------------------------------------------------
# Contract 4: EditableTimelineInterchange & OTIO clip.metadata["vip_fvs"]
# ---------------------------------------------------------------------------

_VIP_FVS_METADATA_REQUIRED_KEYS = (
    "schema_version",
    "placement_id",
    "clip_id",
    "occurrence_id",
    "revision_id",
    "source_path",
    "source_sha256",
    "selected_stream_index",
    "core_refinement_id",
    "core_evidence_digest",
    "handle_refinement_id",
    "handle_evidence_digest",
    "source_timebase_num",
    "source_timebase_den",
    "source_core_start_pts",
    "source_core_end_pts",
    "source_handle_start_pts",
    "source_handle_end_pts",
    "active_source_start_pts",
    "active_source_end_pts",
    "track",
    "order_index",
    "timeline_start_ticks",
    "timeline_end_ticks",
    "timeline_timebase_num",
    "timeline_timebase_den",
    "otio_float64_exact",
)


def compute_vip_fvs_metadata_digest(payload: Mapping[str, Any]) -> str:
    """Compute canonical SHA-256 digest over ``clip.metadata['vip_fvs']`` excluding ``provenance_digest``."""
    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a Mapping")
    body = {k: v for k, v in payload.items() if k != "provenance_digest"}
    return canonical_json_digest(body)


def build_otio_clip_vip_fvs_metadata(
    placement: ProposalClipPlacement,
    *,
    otio_float64_exact: bool,
) -> dict[str, Any]:
    """Build canonical ``clip.metadata['vip_fvs']`` provenance payload with SHA-256 digest."""
    if not isinstance(placement, ProposalClipPlacement):
        raise TypeError("placement must be ProposalClipPlacement")
    if not isinstance(otio_float64_exact, bool):
        raise TypeError("otio_float64_exact must be bool")
    payload: dict[str, Any] = {
        "schema_version": OTIO_CLIP_PROVENANCE_SCHEMA,
        "placement_id": placement.placement_id,
        "clip_id": placement.clip_id,
        "occurrence_id": placement.occurrence_id,
        "revision_id": placement.revision_id,
        "source_path": placement.source_path,
        "source_sha256": placement.source_sha256,
        "selected_stream_index": placement.selected_stream_index,
        "core_refinement_id": placement.core_refinement_id,
        "core_evidence_digest": placement.core_evidence_digest,
        "handle_refinement_id": placement.handle_refinement_id,
        "handle_evidence_digest": placement.handle_evidence_digest,
        "source_timebase_num": placement.source_timebase_num,
        "source_timebase_den": placement.source_timebase_den,
        "source_core_start_pts": placement.source_core_start_pts,
        "source_core_end_pts": placement.source_core_end_pts,
        "source_handle_start_pts": placement.source_handle_start_pts,
        "source_handle_end_pts": placement.source_handle_end_pts,
        "active_source_start_pts": placement.active_source_start_pts,
        "active_source_end_pts": placement.active_source_end_pts,
        "track": placement.track,
        "order_index": placement.order_index,
        "timeline_start_ticks": placement.timeline_start_ticks,
        "timeline_end_ticks": placement.timeline_end_ticks,
        "timeline_timebase_num": placement.timeline_timebase_num,
        "timeline_timebase_den": placement.timeline_timebase_den,
        "otio_float64_exact": otio_float64_exact,
    }
    payload["provenance_digest"] = compute_vip_fvs_metadata_digest(payload)
    return payload


def verify_otio_clip_vip_fvs_metadata(metadata: Mapping[str, Any] | None) -> dict[str, Any]:
    """Verify ``clip.metadata['vip_fvs']`` presence, structure, and SHA-256 provenance digest."""
    if not isinstance(metadata, Mapping) or "vip_fvs" not in metadata:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_MISSING)
    raw = metadata["vip_fvs"]
    if not isinstance(raw, Mapping) or not raw:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_MISSING)
    declared_digest = raw.get("provenance_digest")
    if declared_digest is None:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_MISSING)

    if any(key not in raw for key in _VIP_FVS_METADATA_REQUIRED_KEYS):
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)
    if raw.get("schema_version") != OTIO_CLIP_PROVENANCE_SCHEMA:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)
    if not isinstance(declared_digest, str):
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)
    try:
        validate_digest(declared_digest)
    except ValueError as exc:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED) from exc

    thawed = thaw_value(raw)
    try:
        computed = compute_vip_fvs_metadata_digest(thawed)
    except (TypeError, ValueError) as exc:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED) from exc
    if computed != declared_digest:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)

    try:
        src_start = _require_exact_int(thawed["active_source_start_pts"], "active_source_start_pts")
        src_end = _require_exact_int(thawed["active_source_end_pts"], "active_source_end_pts")
        tl_start = _require_exact_int(
            thawed["timeline_start_ticks"], "timeline_start_ticks", minimum=0
        )
        tl_end = _require_exact_int(thawed["timeline_end_ticks"], "timeline_end_ticks", minimum=1)
        if src_end <= src_start or tl_end <= tl_start:
            raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)
        src_dur = source_time_rational(
            src_end - src_start,
            thawed["source_timebase_num"],
            thawed["source_timebase_den"],
        )
        tl_dur = source_time_rational(
            tl_end - tl_start,
            thawed["timeline_timebase_num"],
            thawed["timeline_timebase_den"],
        )
    except (TypeError, ValueError) as exc:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED) from exc
    if src_dur <= 0 or tl_dur <= 0 or src_dur != tl_dur:
        raise ReelsContractError(OTIO_PROVENANCE_METADATA_TAMPERED)
    return thawed


def _placements_are_float64_exact(placements: Sequence[ProposalClipPlacement]) -> bool:
    for p in placements:
        for pts in (
            p.source_handle_start_pts,
            p.source_core_start_pts,
            p.source_core_end_pts,
            p.source_handle_end_pts,
            p.active_source_start_pts,
            p.active_source_end_pts,
        ):
            _, _, ok = otio_rational_time_components(
                pts,
                p.source_timebase_num,
                p.source_timebase_den,
                strict=False,
            )
            if not ok:
                return False
        for ticks in (p.timeline_start_ticks, p.timeline_end_ticks):
            _, _, ok = otio_rational_time_components(
                ticks,
                p.timeline_timebase_num,
                p.timeline_timebase_den,
                strict=False,
            )
            if not ok:
                return False
    return True


_EDITABLE_TIMELINE_INTERCHANGE_FIELDS = (
    "schema_version",
    "interchange_id",
    "timeline_domain_id",
    "timeline_timebase_num",
    "timeline_timebase_den",
    "placements",
    "variant_id",
    "variant_digest",
    "proposal_set_digest",
    "synthetic_plan_digest",
    "otio_schema_mode",
    "otio_float64_exact",
    "otio_library_verification",
    "external_nle_import",
    "evidence_class",
    "binding_eligible",
    "export_eligible",
    "interchange_digest",
)


@dataclass(frozen=True)
class EditableTimelineInterchange:
    """Tier 1 exact-rational editable timeline interchange & OTIO fidelity metadata."""

    interchange_id: str
    timeline_domain_id: str
    timeline_timebase_num: int
    timeline_timebase_den: int
    placements: tuple[ProposalClipPlacement, ...]
    variant_id: str | None = None
    variant_digest: str | None = None
    proposal_set_digest: str | None = None
    synthetic_plan_digest: str | None = None
    otio_schema_mode: Literal["OPENTIMELINEIO", "EXPERIMENTAL_OTIO_LIKE"] = "EXPERIMENTAL_OTIO_LIKE"
    otio_float64_exact: bool = True
    otio_library_verification: Literal["VERIFIED", "NOT_OBSERVED"] = "NOT_OBSERVED"
    external_nle_import: Literal["NOT_OBSERVED"] = "NOT_OBSERVED"
    evidence_class: Literal["EDITORIAL_INFERENCE"] = "EDITORIAL_INFERENCE"
    binding_eligible: Literal[False] = False
    export_eligible: Literal[False] = False
    schema_version: str = EDITABLE_TIMELINE_INTERCHANGE_SCHEMA
    interchange_digest: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != EDITABLE_TIMELINE_INTERCHANGE_SCHEMA:
            raise ReelsContractError(
                f"schema_version must equal {EDITABLE_TIMELINE_INTERCHANGE_SCHEMA!r}"
            )
        _require_non_empty_str(self.interchange_id, "interchange_id")
        _require_non_empty_str(self.timeline_domain_id, "timeline_domain_id")
        _require_exact_int(self.timeline_timebase_num, "timeline_timebase_num", minimum=1)
        _require_exact_int(self.timeline_timebase_den, "timeline_timebase_den", minimum=1)

        if self.external_nle_import != "NOT_OBSERVED":
            raise ReelsContractError("external_nle_import must remain 'NOT_OBSERVED'")
        if self.evidence_class != "EDITORIAL_INFERENCE":
            raise ReelsContractError("EditableTimelineInterchange evidence_class must be 'EDITORIAL_INFERENCE'")
        if self.binding_eligible is not False:
            raise ReelsContractError("EditableTimelineInterchange binding_eligible must be False")
        if self.export_eligible is not False:
            raise ReelsContractError("EditableTimelineInterchange export_eligible must be False")

        if self.otio_schema_mode not in OTIO_SCHEMA_MODES:
            raise ReelsContractError(f"invalid otio_schema_mode: {self.otio_schema_mode!r}")
        if self.otio_library_verification not in OTIO_LIBRARY_VERIFICATION_STATES:
            raise ReelsContractError(
                f"invalid otio_library_verification: {self.otio_library_verification!r}"
            )
        if self.otio_schema_mode == "EXPERIMENTAL_OTIO_LIKE" and self.otio_library_verification != "NOT_OBSERVED":
            raise ReelsContractError(
                "EXPERIMENTAL_OTIO_LIKE mode requires otio_library_verification='NOT_OBSERVED'"
            )
        if not isinstance(self.otio_float64_exact, bool):
            raise TypeError("otio_float64_exact must be bool")

        if self.variant_id is not None:
            _require_non_empty_str(self.variant_id, "variant_id")
        for digest_name in ("variant_digest", "proposal_set_digest", "synthetic_plan_digest"):
            val = getattr(self, digest_name)
            if val is not None:
                _require_sha256(val, digest_name)

        if not isinstance(self.placements, tuple) or not self.placements:
            raise ReelsContractError("placements must be a non-empty tuple of ProposalClipPlacement")
        if any(not isinstance(p, ProposalClipPlacement) for p in self.placements):
            raise TypeError("all placements must be ProposalClipPlacement")
        if len({p.placement_id for p in self.placements}) != len(self.placements):
            raise ReelsContractError("duplicate placement_id in EditableTimelineInterchange")

        expected_r_tl = shared_timeline_rate(
            [(p.source_timebase_num, p.source_timebase_den) for p in self.placements]
        )
        if self.timeline_timebase_num != 1 or self.timeline_timebase_den != expected_r_tl:
            raise ReelsContractError(
                f"timeline timebase must be 1/{expected_r_tl}, got {self.timeline_timebase_num}/{self.timeline_timebase_den}"
            )
        for p in self.placements:
            if (p.timeline_timebase_num, p.timeline_timebase_den) != (
                self.timeline_timebase_num,
                self.timeline_timebase_den,
            ):
                raise ReelsContractError(TIMEBASE_MISMATCH)

        _validate_placements_with_gate3(
            self.timeline_domain_id,
            self.timeline_timebase_num,
            self.timeline_timebase_den,
            self.placements,
        )

        actual_float64_exact = _placements_are_float64_exact(self.placements)
        if self.otio_float64_exact and not actual_float64_exact:
            raise ReelsContractError(OTIO_FLOAT64_CAPACITY_EXCEEDED)

        computed = canonical_json_digest(self._digest_payload())
        if not self.interchange_digest:
            object.__setattr__(self, "interchange_digest", computed)
        else:
            _require_sha256(self.interchange_digest, "interchange_digest")
            if self.interchange_digest != computed:
                raise ReelsContractError("interchange_digest does not match canonical payload")

    def _digest_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interchange_id": self.interchange_id,
            "timeline_domain_id": self.timeline_domain_id,
            "timeline_timebase_num": self.timeline_timebase_num,
            "timeline_timebase_den": self.timeline_timebase_den,
            "placements": [p.to_record() for p in self.placements],
            "variant_id": self.variant_id,
            "variant_digest": self.variant_digest,
            "proposal_set_digest": self.proposal_set_digest,
            "synthetic_plan_digest": self.synthetic_plan_digest,
            "otio_schema_mode": self.otio_schema_mode,
            "otio_float64_exact": self.otio_float64_exact,
            "otio_library_verification": self.otio_library_verification,
            "external_nle_import": self.external_nle_import,
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
            "export_eligible": self.export_eligible,
        }

    def to_record(self) -> dict[str, Any]:
        record = self._digest_payload()
        record["interchange_digest"] = self.interchange_digest
        return record

    def digest(self) -> str:
        return self.interchange_digest

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> EditableTimelineInterchange:
        if not isinstance(record, Mapping):
            raise TypeError("EditableTimelineInterchange record must be a Mapping")
        if set(record.keys()) != set(_EDITABLE_TIMELINE_INTERCHANGE_FIELDS):
            raise ReelsContractError("EditableTimelineInterchange record keys mismatch")
        interchange_digest = _require_record_digest(
            record["interchange_digest"], "interchange_digest"
        )
        placements_raw = record["placements"]
        if not isinstance(placements_raw, (list, tuple)):
            raise TypeError("placements must be a sequence")
        return cls(
            interchange_id=record["interchange_id"],
            timeline_domain_id=record["timeline_domain_id"],
            timeline_timebase_num=record["timeline_timebase_num"],
            timeline_timebase_den=record["timeline_timebase_den"],
            placements=tuple(ProposalClipPlacement.from_record(p) for p in placements_raw),
            variant_id=record["variant_id"],
            variant_digest=record["variant_digest"],
            proposal_set_digest=record["proposal_set_digest"],
            synthetic_plan_digest=record["synthetic_plan_digest"],
            otio_schema_mode=record["otio_schema_mode"],
            otio_float64_exact=record["otio_float64_exact"],
            otio_library_verification=record["otio_library_verification"],
            external_nle_import=record["external_nle_import"],
            evidence_class=record["evidence_class"],
            binding_eligible=record["binding_eligible"],
            export_eligible=record["export_eligible"],
            schema_version=record["schema_version"],
            interchange_digest=interchange_digest,
        )

    @classmethod
    def from_variant(
        cls,
        variant: ReelsProposalVariant,
        *,
        interchange_id: str,
        proposal_set_digest: str | None = None,
        synthetic_plan_digest: str | None = None,
        otio_schema_mode: Literal["OPENTIMELINEIO", "EXPERIMENTAL_OTIO_LIKE"] = "EXPERIMENTAL_OTIO_LIKE",
        otio_library_verification: Literal["VERIFIED", "NOT_OBSERVED"] = "NOT_OBSERVED",
    ) -> EditableTimelineInterchange:
        if not isinstance(variant, ReelsProposalVariant):
            raise TypeError("variant must be ReelsProposalVariant")
        exact = _placements_are_float64_exact(variant.placements)
        return cls(
            interchange_id=interchange_id,
            timeline_domain_id=variant.timeline_domain_id,
            timeline_timebase_num=variant.timeline_timebase_num,
            timeline_timebase_den=variant.timeline_timebase_den,
            placements=variant.placements,
            variant_id=variant.variant_id,
            variant_digest=variant.variant_digest,
            proposal_set_digest=proposal_set_digest,
            synthetic_plan_digest=synthetic_plan_digest,
            otio_schema_mode=otio_schema_mode,
            otio_float64_exact=exact,
            otio_library_verification=otio_library_verification,
            external_nle_import="NOT_OBSERVED",
        )


__all__ = [
    # Schemas & constants
    "OCCURRENCE_STREAM_BINDING_SCHEMA",
    "MEASURED_CLIP_WITH_HANDLES_SCHEMA",
    "PROPOSAL_CLIP_PLACEMENT_SCHEMA",
    "REELS_PROPOSAL_VARIANT_SCHEMA",
    "REELS_PROPOSAL_SET_SCHEMA",
    "EDITABLE_TIMELINE_INTERCHANGE_SCHEMA",
    "OTIO_CLIP_PROVENANCE_SCHEMA",
    "MULTI_SOURCE_MANIFEST_V1_SCHEMA",
    "MULTI_SOURCE_MANIFEST_V1_1_SCHEMA",
    "MAX_FLOAT64_EXACT_INT",
    "EVIDENCE_CLASSES",
    "NOT_OBSERVED",
    "STREAM_ATTRIBUTION_STATES",
    "OCCURRENCE_IDENTITY_STATES",
    "END_BOUNDARY_EVIDENCE_VALUES",
    "TAIL_END_BOUNDARY_EVIDENCE_VALUES",
    "INTERVAL_END_STATES",
    "LAST_FRAME_EXTENT_STATES",
    "OUT_OF_BOUNDS_POLICIES",
    "OTIO_SCHEMA_MODES",
    "OTIO_COMPAT_VERIFIED",
    "OTIO_COMPAT_EXPERIMENTAL_LIKE",
    "OTIO_LIBRARY_VERIFICATION_STATES",
    "EXTERNAL_NLE_IMPORT_STATES",
    "PROPOSAL_SET_STATUSES",
    # Refusal / error tokens & aliases
    "CANDIDATE_STREAM_IDENTITY_UNESTABLISHED",
    "OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST",
    "SOURCE_OCCURRENCE_AMBIGUOUS",
    "MULTI_SOURCE_HIT_STREAM_MISMATCH",
    "MULTI_SOURCE_LOCATION_SET_MISMATCH",
    "MULTI_SOURCE_STREAM_SELECTION_CONFLICT",
    "DUPLICATE_PTS_BOUNDARY_AMBIGUOUS",
    "TERMINAL_FRAME_EXTENT_UNCERTAIN",
    "TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL",
    "DISCONTINUITY_SPANNED",
    "TIMEBASE_MISMATCH",
    "STREAM_IDENTITY_MISMATCH",
    "INSUFFICIENT_DIVERSITY",
    "OTIO_FLOAT64_CAPACITY_EXCEEDED",
    "OTIO_PROVENANCE_METADATA_MISSING",
    "OTIO_PROVENANCE_METADATA_TAMPERED",
    "ERR_CANDIDATE_STREAM_IDENTITY_UNESTABLISHED",
    "ERR_OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST",
    "ERR_SOURCE_OCCURRENCE_AMBIGUOUS",
    "ERR_MULTI_SOURCE_HIT_STREAM_MISMATCH",
    "ERR_MULTI_SOURCE_LOCATION_SET_MISMATCH",
    "ERR_MULTI_SOURCE_STREAM_SELECTION_CONFLICT",
    "ERR_DUPLICATE_PTS_BOUNDARY_AMBIGUOUS",
    "ERR_TERMINAL_FRAME_EXTENT_UNCERTAIN",
    "ERR_TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL",
    "ERR_DISCONTINUITY_SPANNED",
    "ERR_TIMEBASE_MISMATCH",
    "ERR_STREAM_IDENTITY_MISMATCH",
    "ERR_INSUFFICIENT_DIVERSITY",
    "ERR_OTIO_FLOAT64_CAPACITY_EXCEEDED",
    "ERR_OTIO_PROVENANCE_METADATA_MISSING",
    "ERR_OTIO_PROVENANCE_METADATA_TAMPERED",
    "ReelsContractError",
    # Canonical JSON & freeze/thaw
    "sha256_hex",
    "canonicalize_for_json",
    "canonical_json_bytes_for",
    "canonical_json_digest",
    "freeze_value",
    "thaw_value",
    "load_canonical_json_bytes",
    # Rational & OTIO helpers
    "source_time_rational",
    "shared_timeline_rate",
    "shared_timeline_timebase",
    "source_pts_to_timeline_ticks",
    "source_duration_to_timeline_ticks",
    "check_float64_exact_rational",
    "otio_rational_time_components",
    "compute_vip_fvs_metadata_digest",
    "build_otio_clip_vip_fvs_metadata",
    "verify_otio_clip_vip_fvs_metadata",
    # Contract classes & bridge
    "OccurrenceStreamBinding",
    "MeasuredClipWithHandles",
    "ProposalClipPlacement",
    "ReelsProposalVariant",
    "ReelsProposalSet",
    "build_synthetic_edit_plan_from_variant",
    "EditableTimelineInterchange",
]

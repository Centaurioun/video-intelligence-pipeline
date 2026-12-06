"""Typed, provider-neutral query modality envelope.

Reference modalities are declared extension seams only. This module carries
opaque provenance references; it never loads, decodes, uploads, or embeds media.
"""
from __future__ import annotations

import math
import os
import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping


class QueryModality(str, Enum):
    TEXT = "TEXT"
    IMAGE_REFERENCE = "IMAGE_REFERENCE"
    VIDEO_REFERENCE = "VIDEO_REFERENCE"


class CapabilityLevel(str, Enum):
    DECLARED = "DECLARED"
    EXECUTABLE = "EXECUTABLE"


class ModalityAvailability(str, Enum):
    AVAILABLE = "AVAILABLE"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    NOT_OBSERVED = "NOT_OBSERVED"


class TerminologyStatus(str, Enum):
    CANONICAL = "CANONICAL"
    ALIAS = "ALIAS"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class TerminologyResolution:
    """A lookup suggestion that never rewrites the user's query."""

    original_query: str
    lookup_key: str
    canonical_terms: tuple[str, ...]
    status: TerminologyStatus
    catalog_version: str = "builtin-exploratory-v1"
    matches: tuple[object, ...] = ()
    query_variants: tuple[str, ...] = ()
    variant_provenance: tuple[tuple[str, str], ...] = ()
    review_state: str = "PENDING_BALLET_SME_REVIEW"


def normalize_lookup_text(text: str) -> str:
    """Normalize only for deterministic lookup; retain the original query."""
    if not isinstance(text, str):
        raise TypeError("query must be str")
    nfc = unicodedata.normalize("NFC", text)
    turkish_folded = nfc.replace("\u0130", "i").replace("\u0131", "i").casefold()
    decomposed = unicodedata.normalize("NFD", turkish_folded)
    without_marks = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return " ".join(without_marks.split())


_CANONICAL_TERMS = (
    "arabesque", "attitude", "plié", "tendu", "dégagé", "développé", "pirouette", "relevé",
)
_CANONICAL_BY_LOOKUP = {normalize_lookup_text(term): term for term in _CANONICAL_TERMS}
_ALIASES_BY_LOOKUP = {
    normalize_lookup_text(alias): canonical
    for alias, canonical in {
        "arabesk": "arabesque",
        "atitüd": "attitude",
        "pile": "plié",
        "pliye": "plié",
        "plie": "plié",
        "tendo": "tendu",
        "degaje": "dégagé",
        "degage": "dégagé",
        "develope": "développé",
        "developpe": "développé",
        "piruet": "pirouette",
        "pirüet": "pirouette",
        "röleve": "relevé",
        "releve": "relevé",
    }.items()
}


def resolve_terminology(query: str) -> TerminologyResolution:
    """Resolve bounded catalog suggestions; the submitted query stays searchable."""
    from .terminology_catalog import resolve_terms

    resolved = resolve_terms(query)
    key = normalize_lookup_text(query)
    exact_surface = unicodedata.normalize("NFC", " ".join(query.split())).casefold()
    status = (TerminologyStatus.AMBIGUOUS if resolved.ambiguous else
              TerminologyStatus.CANONICAL if (resolved.canonical_terms and
                  exact_surface == resolved.canonical_terms[0].casefold() and len(resolved.matches) == 1)
              else TerminologyStatus.ALIAS if resolved.canonical_terms else TerminologyStatus.UNKNOWN)
    return TerminologyResolution(query, key, resolved.canonical_terms, status,
                                 resolved.catalog_version, resolved.matches,
                                 resolved.query_variants, resolved.variant_provenance,
                                 resolved.review_state)


@dataclass(frozen=True)
class CoarseReferenceInterval:
    """Non-binding interval on a referenced query asset, never source PTS."""

    start_seconds: float
    end_seconds: float
    timebase: str = "seconds"

    def __post_init__(self) -> None:
        if (isinstance(self.start_seconds, bool) or isinstance(self.end_seconds, bool)
                or not isinstance(self.start_seconds, (int, float))
                or not isinstance(self.end_seconds, (int, float))
                or not math.isfinite(self.start_seconds) or not math.isfinite(self.end_seconds)
                or self.start_seconds < 0 or self.end_seconds <= self.start_seconds):
            raise ValueError("INVALID_COARSE_REFERENCE_INTERVAL")
        if self.timebase != "seconds":
            raise ValueError("UNSUPPORTED_REFERENCE_INTERVAL_TIMEBASE")
        object.__setattr__(self, "start_seconds", float(self.start_seconds))
        object.__setattr__(self, "end_seconds", float(self.end_seconds))


@dataclass(frozen=True)
class ReferenceQuery:
    """Opaque reference plus required provenance; contains no media payload."""

    reference_id: str
    provenance_ref: str
    source_revision_ref: str
    interval: CoarseReferenceInterval | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.reference_id, "REFERENCE_ID_REQUIRED")
        if _looks_like_path(self.reference_id):
            raise ValueError("REFERENCE_ID_MUST_NOT_BE_PATH")
        _require_identifier(self.provenance_ref, "PROVENANCE_REF_REQUIRED")
        _require_identifier(self.source_revision_ref, "SOURCE_REVISION_REF_REQUIRED")
        if self.interval is not None and not isinstance(self.interval, CoarseReferenceInterval):
            raise TypeError("interval must be CoarseReferenceInterval")


@dataclass(frozen=True)
class QueryEnvelope:
    """Closed query shape with modality capability separated from availability."""

    modality: QueryModality
    text: str | None = None
    reference: ReferenceQuery | None = None
    capability: CapabilityLevel | None = None
    availability: ModalityAvailability | None = None

    def __post_init__(self) -> None:
        try:
            modality = self.modality if isinstance(self.modality, QueryModality) else QueryModality(self.modality)
        except (ValueError, TypeError) as exc:
            raise ValueError("UNSUPPORTED_QUERY_MODALITY") from exc
        object.__setattr__(self, "modality", modality)
        if self.capability is not None and not isinstance(self.capability, CapabilityLevel):
            try:
                object.__setattr__(self, "capability", CapabilityLevel(self.capability))
            except (ValueError, TypeError) as exc:
                raise ValueError("INVALID_CAPABILITY_LEVEL") from exc
        if self.availability is not None and not isinstance(self.availability, ModalityAvailability):
            try:
                object.__setattr__(self, "availability", ModalityAvailability(self.availability))
            except (ValueError, TypeError) as exc:
                raise ValueError("INVALID_MODALITY_AVAILABILITY") from exc
        if self.capability is None:
            object.__setattr__(self, "capability", CapabilityLevel.EXECUTABLE if modality is QueryModality.TEXT else CapabilityLevel.DECLARED)
        if self.availability is None:
            object.__setattr__(self, "availability", ModalityAvailability.AVAILABLE if modality is QueryModality.TEXT else ModalityAvailability.NOT_AVAILABLE)

        if modality is QueryModality.TEXT:
            if self.reference is not None or not isinstance(self.text, str) or not self.text.strip():
                raise ValueError("TEXT_QUERY_REQUIRED")
            normalized = " ".join(self.text.split())
            object.__setattr__(self, "text", normalized)
            if self.capability is not CapabilityLevel.EXECUTABLE or self.availability is not ModalityAvailability.AVAILABLE:
                raise ValueError("TEXT_QUERY_NOT_EXECUTABLE")
        else:
            if self.text is not None or not isinstance(self.reference, ReferenceQuery):
                raise ValueError("REFERENCE_QUERY_REQUIRED")
            if self.capability is not CapabilityLevel.DECLARED or self.availability is not ModalityAvailability.NOT_AVAILABLE:
                raise ValueError("REFERENCE_MODALITY_NOT_EXECUTABLE")

    @classmethod
    def from_text(cls, text: str) -> "QueryEnvelope":
        return cls(modality=QueryModality.TEXT, text=text)

    @classmethod
    def from_reference(
        cls, modality: QueryModality, reference: ReferenceQuery
    ) -> "QueryEnvelope":
        return cls(modality=modality, reference=reference)

    @classmethod
    def activate_reference(
        cls,
        modality: QueryModality,
        reference: ReferenceQuery,
        *,
        gate: "ReferenceCapabilityGate",
    ) -> "ActivatedReferenceQuery":
        """Activate a reference query only through a server-owned capability gate (F69-01, F70-01)."""
        if type(modality) is not QueryModality or modality not in (
            QueryModality.IMAGE_REFERENCE,
            QueryModality.VIDEO_REFERENCE,
        ):
            raise ValueError("UNSUPPORTED_QUERY_MODALITY")
        if not isinstance(gate, ReferenceCapabilityGate):
            raise PermissionError("REFERENCE_CAPABILITY_NOT_AUTHORIZED")
        if not isinstance(reference, ReferenceQuery):
            raise ValueError("REFERENCE_QUERY_REQUIRED")
        if modality is QueryModality.IMAGE_REFERENCE and not gate.allow_image_reference:
            raise PermissionError("REFERENCE_CAPABILITY_NOT_AUTHORIZED")
        if modality is QueryModality.VIDEO_REFERENCE and not gate.allow_video_reference:
            raise PermissionError("REFERENCE_CAPABILITY_NOT_AUTHORIZED")
        return ActivatedReferenceQuery(
            modality=modality,
            reference=reference,
            runtime_identity=gate.runtime_identity,
        )

    @property
    def executable(self) -> bool:
        return self.capability is CapabilityLevel.EXECUTABLE and self.availability is ModalityAvailability.AVAILABLE

    def to_dict(self) -> dict[str, Any]:
        reference = None
        if self.reference is not None:
            reference = {
                "reference_id": self.reference.reference_id,
                "provenance_ref": self.reference.provenance_ref,
                "source_revision_ref": self.reference.source_revision_ref,
                "interval": None if self.reference.interval is None else {
                    "start_seconds": self.reference.interval.start_seconds,
                    "end_seconds": self.reference.interval.end_seconds,
                    "timebase": self.reference.interval.timebase,
                },
            }
        return {
            "modality": self.modality.value,
            "text": self.text,
            "reference": reference,
            "capability": self.capability.value,
            "availability": self.availability.value,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "QueryEnvelope":
        if not isinstance(value, Mapping):
            raise TypeError("query envelope must be a mapping")
        allowed = {"modality", "text", "reference", "capability", "availability"}
        if set(value) - allowed:
            raise ValueError("UNKNOWN_QUERY_ENVELOPE_FIELDS")
        ref_value = value.get("reference")
        reference = None
        if ref_value is not None:
            if not isinstance(ref_value, Mapping):
                raise TypeError("reference must be a mapping")
            allowed_ref = {"reference_id", "provenance_ref", "source_revision_ref", "interval"}
            if set(ref_value) - allowed_ref:
                raise ValueError("UNKNOWN_REFERENCE_QUERY_FIELDS")
            interval_value = ref_value.get("interval")
            interval = None
            if interval_value is not None:
                if not isinstance(interval_value, Mapping) or set(interval_value) - {"start_seconds", "end_seconds", "timebase"}:
                    raise ValueError("INVALID_COARSE_REFERENCE_INTERVAL")
                interval = CoarseReferenceInterval(**interval_value)
            reference = ReferenceQuery(
                reference_id=ref_value.get("reference_id"),
                provenance_ref=ref_value.get("provenance_ref"),
                source_revision_ref=ref_value.get("source_revision_ref"),
                interval=interval,
            )
        return cls(
            modality=value.get("modality"),
            text=value.get("text"),
            reference=reference,
            capability=value.get("capability"),
            availability=value.get("availability"),
        )


def _require_identifier(value: object, error: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error)


def _looks_like_path(value: str) -> bool:
    # Identifiers are opaque tokens; path/URI locators and OS path objects are
    # deliberately not accepted as identity shortcuts.
    return (isinstance(value, os.PathLike) or value.startswith(("/", "\\", "file:"))
            or re.match(r"^[A-Za-z]:", value) is not None
            or "/" in value or "\\" in value or bool(Path(value).drive))


__all__ = [
    "CapabilityLevel",
    "CoarseReferenceInterval",
    "ModalityAvailability",
    "QueryEnvelope",
    "QueryModality",
    "ReferenceQuery",
    "TerminologyResolution",
    "TerminologyStatus",
    "normalize_lookup_text",
    "resolve_terminology",
]


_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)


@dataclass(frozen=True)
class ReferenceCapabilityGate:
    """Server-owned runtime capability gate for reference modalities (F69-01, F70-01)."""

    allow_image_reference: bool = False
    allow_video_reference: bool = False
    runtime_identity: str = ""

    def __post_init__(self) -> None:
        if type(self.allow_image_reference) is not bool or type(self.allow_video_reference) is not bool:
            raise ValueError("REFERENCE_CAPABILITY_GATE_INVALID")
        if not isinstance(self.runtime_identity, str) or _SHA256_RE.fullmatch(self.runtime_identity) is None:
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_INVALID")


@dataclass(frozen=True)
class ActivatedReferenceQuery:
    """Executable reference query produced only by ReferenceCapabilityGate (F69-01, F70-01)."""

    modality: QueryModality
    reference: ReferenceQuery
    runtime_identity: str
    capability: CapabilityLevel = CapabilityLevel.EXECUTABLE
    availability: ModalityAvailability = ModalityAvailability.AVAILABLE
    coarse_interval_is_native_pts: bool = False

    def __post_init__(self) -> None:
        if type(self.modality) is not QueryModality or self.modality not in (
            QueryModality.IMAGE_REFERENCE,
            QueryModality.VIDEO_REFERENCE,
        ):
            raise ValueError("UNSUPPORTED_QUERY_MODALITY")
        if not isinstance(self.reference, ReferenceQuery):
            raise ValueError("REFERENCE_QUERY_REQUIRED")
        if not isinstance(self.runtime_identity, str) or _SHA256_RE.fullmatch(self.runtime_identity) is None:
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_INVALID")
        if self.capability is not CapabilityLevel.EXECUTABLE or self.availability is not ModalityAvailability.AVAILABLE:
            raise ValueError("REFERENCE_MODALITY_NOT_EXECUTABLE")
        if self.coarse_interval_is_native_pts is not False:
            raise ValueError("COARSE_INTERVAL_NOT_NATIVE_PTS")

    @property
    def executable(self) -> bool:
        return True


@dataclass(frozen=True)
class TrustedReferenceConsumptionContext:
    """Server-owned runtime consumption context required before any encoder invocation (F71-04, F72-02)."""

    allow_image_reference: bool = False
    allow_video_reference: bool = False
    expected_point_runtime_identity: str | None = None
    expected_video_profile_fingerprint: str | None = None

    def __post_init__(self) -> None:
        if type(self.allow_image_reference) is not bool or type(self.allow_video_reference) is not bool:
            raise ValueError("REFERENCE_TRUSTED_CONTEXT_INVALID")
        for val in (self.expected_point_runtime_identity, self.expected_video_profile_fingerprint):
            if val is not None and (type(val) is not str or _SHA256_RE.fullmatch(val) is None):
                raise ValueError("REFERENCE_TRUSTED_CONTEXT_INVALID")


def validate_reference_consumption(
    descriptor: ActivatedReferenceQuery,
    *,
    target_representation: str,
    trusted_context: TrustedReferenceConsumptionContext | None,
    actual_runtime_identity: str | None = None,
    actual_profile_fingerprint: str | None = None,
    admitted_reference: object | None = None,
) -> None:
    """Validate an activated reference descriptor against server-owned runtime trust and admitted media (F71-04, F72-02)."""
    if not isinstance(trusted_context, TrustedReferenceConsumptionContext):
        raise PermissionError("REFERENCE_TRUSTED_CONTEXT_REQUIRED")
    if not isinstance(descriptor, ActivatedReferenceQuery):
        raise ValueError("REFERENCE_DESCRIPTOR_REQUIRED")
    if admitted_reference is None:
        raise ValueError("REFERENCE_ADMISSION_REQUIRED")
    if (
        getattr(admitted_reference, "reference_id", None) != descriptor.reference.reference_id
        or getattr(admitted_reference, "source_revision_id", None) != descriptor.reference.source_revision_ref
    ):
        raise ValueError("REFERENCE_ADMISSION_MISMATCH")
    if descriptor.modality is QueryModality.IMAGE_REFERENCE:
        if not trusted_context.allow_image_reference:
            raise PermissionError("REFERENCE_CAPABILITY_NOT_AUTHORIZED")
        if target_representation != "POINT":
            raise ValueError("REFERENCE_REPRESENTATION_MISMATCH")
        if (
            not trusted_context.expected_point_runtime_identity
            or descriptor.runtime_identity != trusted_context.expected_point_runtime_identity
            or actual_runtime_identity != trusted_context.expected_point_runtime_identity
        ):
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")
    elif descriptor.modality is QueryModality.VIDEO_REFERENCE:
        if not trusted_context.allow_video_reference:
            raise PermissionError("REFERENCE_CAPABILITY_NOT_AUTHORIZED")
        if target_representation != "VIDEO_WINDOW":
            raise ValueError("REFERENCE_REPRESENTATION_MISMATCH")
        if (
            not trusted_context.expected_video_profile_fingerprint
            or descriptor.runtime_identity != trusted_context.expected_video_profile_fingerprint
            or actual_profile_fingerprint != trusted_context.expected_video_profile_fingerprint
        ):
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")
    else:
        raise ValueError("UNSUPPORTED_QUERY_MODALITY")

"""Closed Gate 1 domain vocabularies and validated opaque identifiers."""

from dataclasses import dataclass
from enum import StrEnum

from .errors import ErrorCode, Gate1Error


class StageStatus(StrEnum):
    PLANNED = "PLANNED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    BLOCKED = "BLOCKED"


class ProviderStatus(StrEnum):
    SUCCESS = "SUCCESS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    UNSUPPORTED = "UNSUPPORTED"
    ESCALATED = "ESCALATED"


class AssertionStatus(StrEnum):
    ACTIVE = "ACTIVE"
    UNCERTAIN = "UNCERTAIN"
    NOT_OBSERVED = "NOT_OBSERVED"
    SUPERSEDED = "SUPERSEDED"


class EvidenceClass(StrEnum):
    MEASURED = "MEASURED"
    MATCHED = "MATCHED"
    VISUALLY_OBSERVED = "VISUALLY_OBSERVED"
    AUDIO_OBSERVED = "AUDIO_OBSERVED"
    EDITORIAL_INFERENCE = "EDITORIAL_INFERENCE"


class ReviewStatus(StrEnum):
    UNREVIEWED = "UNREVIEWED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    AMBIGUOUS = "AMBIGUOUS"


class BenchmarkStatus(StrEnum):
    PLANNED = "PLANNED"
    VALID = "VALID"
    INVALID_PROTOCOL = "INVALID_PROTOCOL"
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_RUN = "NOT_RUN"


class EditQCStatus(StrEnum):
    DRAFT = "DRAFT"
    REFINED = "REFINED"
    REVIEWED = "REVIEWED"
    RENDERED = "RENDERED"
    PASS = "PASS"
    REVISE = "REVISE"
    BLOCKED = "BLOCKED"


class Disposition(StrEnum):
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    OMITTED = "OMITTED"
    QUARANTINED = "QUARANTINED"


class ExecutionStatus(StrEnum):
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    NOT_RUN = "NOT_RUN"
    BLOCKED = "BLOCKED"


class Validity(StrEnum):
    VALID = "VALID"
    INVALID_PROTOCOL = "INVALID_PROTOCOL"
    UNKNOWN = "UNKNOWN"


class Outcome(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    NO_CONCLUSION = "NO_CONCLUSION"


@dataclass(frozen=True, slots=True)
class OpaqueId:
    """Base for distinct non-empty identifier value objects."""

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value or self.value.strip() != self.value:
            raise Gate1Error(ErrorCode.INVALID_IDENTIFIER, "identifier must be a non-empty trimmed string")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class SourceOccurrenceId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class SourceRevisionId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class LeakageGroupId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class ArtifactId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class UnitId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class AttemptId(OpaqueId):
    pass


@dataclass(frozen=True, slots=True)
class ByteIdentity:
    digest_algorithm: str
    digest: str
    byte_count: int

    def __post_init__(self) -> None:
        if (
            self.digest_algorithm != "SHA-256"
            or not isinstance(self.digest, str)
            or len(self.digest) != 64
            or any(c not in "0123456789abcdef" for c in self.digest)
        ):
            raise Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, "invalid byte identity digest")
        if not isinstance(self.byte_count, int) or isinstance(self.byte_count, bool) or self.byte_count < 0:
            raise Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, "byte_count must be a non-negative integer")

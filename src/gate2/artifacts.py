"""Task-8 Gate-2 bundle producer: closed, deterministic, fail-closed serialization.

Produced surface
================

``write_bundle(bundle, bundle_root) -> BundleManifest`` writes exactly the seven
members of the canonical bundle set, in the canonical order::

    preregistration.json, workload.json, attempts.jsonl, observations.jsonl,
    fault_recovery.jsonl, decision.json, bundle.json

``bundle.json`` is the manifest: it is NOT a payload, it never names itself in
its own ``artifacts`` array, and it stores NO digest of itself, of its own
record, or of the bundle as a whole.  A bundle digest exists only as a DERIVED
reader-side value (see :func:`derive_bundle_digest`); it is never stored and
never read from the bundle (decision D-L-6).  The manifest carries exactly the
eleven keys in :data:`MANIFEST_KEYS`, and any digest-of-self key is an unknown
property and is refused.

Determinism
===========

Serialization reuses only the canonical primitives: ``gate0.canonical_json``
``canonical_bytes`` (UTF-8, sorted keys, compact separators, no trailing LF) for
the three JSON-object payloads and ``canonical_jsonl_bytes`` /
``normalize_jsonl_bytes`` for the three JSONL payloads (one canonical record per
line, every line LF-terminated including the last, no blank line, ordered by and
unique in ``record_id``).  Digests come from ``gate0.identity.digest_bytes``.
No wall clock, pid, uuid, hostname, CWD, environment value or dict-insertion
order can reach a sealed value or a digest (decision D-L-7): every identity is
either read from the sealed preregistration or supplied by the caller as a
declared string, and every container is emitted in a pinned order.  The manifest
``artifacts`` sequence is the canonical seven-path order restricted to the six
payloads, so unequal orderings cannot silently produce different bundle digests
(decision D-L-8).

Run-level sentinel rules
========================

* If the sealed preregistration does not carry an effective ``ALLOW`` decision
  for every governed artifact type, :func:`write_bundle` raises the canonical
  in-memory ``PreconditionUnmetError`` (``disposition =
  Disposition.PRECONDITION_UNMET``): no governed bundle is written, no decision
  artifact is published, and no directory is created.
* If publication is permitted but the run never began an attempt,
  ``attempts.jsonl`` is NEVER empty: it carries EXACTLY ONE run-level sentinel
  row ``{"record_id": "run_sentinel", "record_kind": "RUN", "status":
  "NOT_STARTED", "attempt_id": null, "reason": <non-blank>}``.  The sentinel is
  not an :class:`~gate2.contracts.AttemptRecord`, no preregistered attempt record
  is fabricated, and it may only be published for a blocked pre-attempt state the
  frozen preregistration actually permits (``blocked_pre_attempt_state``,
  decision D-L-4).
* Once attempts begin, ``attempts.jsonl`` carries exactly one terminal ATTEMPT
  row per preregistered attempt id (exact set equality) and ZERO sentinel rows.
  RUN and ATTEMPT are a closed discriminated union: a row cannot be coerced into
  or counted as the other variant.
* ``observations.jsonl`` and ``fault_recovery.jsonl`` may be exactly 0 bytes only
  when no record of that class was produced AND the sealed
  ``blocked_pre_attempt_state.permitted`` is true; each file is evaluated
  independently.  ``attempts.jsonl`` is never allowed to be empty.  ``\n``,
  whitespace-only and lone-``{}`` files are non-empty and non-canonical.

Path and file safety
====================

Fail-closed on: absolute paths, dot segments, non-normalized forms, backslashes,
NUL/newline, duplicate resolved paths, duplicate ids/refs, dangling references,
symlinks at any member path, non-regular members, unreferenced load-bearing
files, and any missing or unexpected member of the exact seven-path set.  Every
member is resolved only after path-form validation, and the bundle root listing
is checked UNFILTERED.

Validator
=========

``jsonschema`` is deliberately NOT a dependency (decision D-L-9).  The
hand-written strict-closed validator in this module is pinned against
``schemas/gate2/evidence_bundle.json`` by a structural test that asserts the
validator's key, const, enum and order structures EQUAL the schema document's
structures.  ``EXPECTED_BUNDLE_PATHS`` and ``EXPECTED_BUNDLE_FILES`` are
PRODUCER constants: no other module may re-export them, and the Task-9 verifier
must declare its own separate allowlist rather than import them.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import posixpath
import stat
from pathlib import Path
from types import MappingProxyType
from typing import Any, FrozenSet, Mapping, Optional, Sequence, Tuple

from gate0.canonical_json import canonical_bytes, canonical_jsonl_bytes, normalize_jsonl_bytes
from gate0.identity import digest_bytes, opaque_id, validate_digest, validate_opaque_id
from gate2.contracts import (
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    DecisionResult,
    Disposition,
    EvidenceBundle,
    EvidenceClass,
    FaultEvent,
    MetricObservation,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    SealedPreregistration,
)
from gate2.decision import decision_document, validate_decision_document
from gate2.preregistration import PreconditionUnmetError
from gate2.workload import ROOT_C_DIMENSIONS, ROOT_C_DOCUMENT_FIELDS, WorkloadSpec, build_workload, workload_document

# --------------------------------------------------------------------------- #
# Canonical path contract (PRODUCER constants; not to be imported elsewhere)
# --------------------------------------------------------------------------- #
BUNDLE_MANIFEST_PATH = "bundle.json"

PAYLOAD_PATHS: Tuple[str, ...] = (
    "preregistration.json",
    "workload.json",
    "attempts.jsonl",
    "observations.jsonl",
    "fault_recovery.jsonl",
    "decision.json",
)
"""The six payloads, in the pinned canonical lifecycle order (decision D-L-8)."""

EXPECTED_BUNDLE_PATHS: Tuple[str, ...] = PAYLOAD_PATHS + (BUNDLE_MANIFEST_PATH,)
"""The exact seven members, in the pinned canonical order."""

EXPECTED_BUNDLE_FILES: FrozenSet[str] = frozenset(EXPECTED_BUNDLE_PATHS)
"""The same seven names as a set for an unfiltered directory listing check."""

JSON_OBJECT_PAYLOAD_PATHS: Tuple[str, ...] = ("preregistration.json", "workload.json", "decision.json")
JSONL_PAYLOAD_PATHS: Tuple[str, ...] = ("attempts.jsonl", "observations.jsonl", "fault_recovery.jsonl")

GOVERNED_PAYLOAD_ARTIFACT_TYPES: Tuple[str, ...] = (
    "attempts", "decision", "fault_recovery", "observations", "preregistration", "workload",
)
"""The six governed payload artifact types, ordered by ``artifact_type`` for policy_refs."""

GOVERNED_ARTIFACT_TYPES: Tuple[str, ...] = GOVERNED_PAYLOAD_ARTIFACT_TYPES + ("bundle",)
"""The seven governed artifact types the effective ALLOW policy must cover."""

MANIFEST_SCHEMA_VERSION = "gate2.evidence_bundle.v1"
MANIFEST_RECORD_TYPE = "gate2.evidence_bundle"
MANIFEST_SCOPE = Scope.SYNTHETIC_LOCAL.value
PRODUCER_KIND = "deterministic_tool"
POLICY_DECISION_ALLOW = "ALLOW"
RUN_SENTINEL_RECORD_ID = "run_sentinel"
RUN_SENTINEL_STATUS = "NOT_STARTED"
PREREGISTRATION_INPUT_REF_ID = "preregistration_ref"
CODE_IDENTITY_INPUT_REF_ID = "code_identity_ref"
CODE_IDENTITY_PATH = "src/gate2"
OBSERVATION_RECORD_KIND = "OBSERVATION"
MEDIA_TYPE_JSON = "application/json"
MEDIA_TYPE_JSONL = "application/x-ndjson"


@dataclass(frozen=True)
class SchemaBinding:
    """Trusted, verifier-style dispatch entry: never selected by an artifact."""

    path: str
    artifact_type: str
    schema_document: str
    schema_version: str
    media_type: str
    wire_type: str


SCHEMA_DISPATCH: Mapping[str, SchemaBinding] = MappingProxyType({
    "preregistration.json": SchemaBinding(
        "preregistration.json", "preregistration", "preregistration.json",
        "gate2.preregistration.v1", MEDIA_TYPE_JSON, "json_object"),
    "workload.json": SchemaBinding(
        "workload.json", "workload", "workload.json",
        "gate2.workload.v1", MEDIA_TYPE_JSON, "json_object"),
    "attempts.jsonl": SchemaBinding(
        "attempts.jsonl", "attempts", "measurement.json",
        "gate2.measurement.v1", MEDIA_TYPE_JSONL, "jsonl"),
    "observations.jsonl": SchemaBinding(
        "observations.jsonl", "observations", "measurement.json",
        "gate2.measurement.v1", MEDIA_TYPE_JSONL, "jsonl"),
    "fault_recovery.jsonl": SchemaBinding(
        "fault_recovery.jsonl", "fault_recovery", "fault_recovery.json",
        "gate2.fault_recovery.v1", MEDIA_TYPE_JSONL, "jsonl"),
    "decision.json": SchemaBinding(
        "decision.json", "decision", "decision.json",
        "gate2.decision.v1", MEDIA_TYPE_JSON, "json_object"),
    BUNDLE_MANIFEST_PATH: SchemaBinding(
        BUNDLE_MANIFEST_PATH, "manifest", "evidence_bundle.json",
        MANIFEST_SCHEMA_VERSION, MEDIA_TYPE_JSON, "json_object"),
})
"""Path -> trusted artifact type, schema document, schema version and wire type."""

MANIFEST_KEYS: Tuple[str, ...] = (
    "schema_version", "record_type", "bundle_id", "run_id", "preregistration_id",
    "protocol_version", "scope", "producer", "policy_refs", "input_refs", "artifacts",
)
"""The exact eleven manifest keys.  No self-digest key may exist."""

MANIFEST_FORBIDDEN_KEYS: FrozenSet[str] = frozenset({
    "digest", "record_digest", "manifest_digest", "bundle_digest", "self_digest",
    "verified_at", "created_at", "timestamp", "verifier", "report", "valid",
})
"""Any of these on the manifest is an unknown property and is refused (D-L-6)."""

PRODUCER_FIELDS: Tuple[str, ...] = (
    "producer_id", "producer_kind", "producer_version", "execution_commit", "root_c_commit",
)
POLICY_REF_FIELDS: Tuple[str, ...] = (
    "artifact_type", "policy_decision_id", "decision", "policy_digest",
)
INPUT_REF_FIELDS: Tuple[str, ...] = ("ref_id", "path", "digest")
ARTIFACT_ENTRY_FIELDS: Tuple[str, ...] = (
    "path", "artifact_type", "schema_version", "media_type", "digest", "byte_count", "record_count",
)

ATTEMPT_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "run_id", "attempt_id", "process_id", "terminal_state",
    "validity", "preregistration_id", "exclusion_reason",
)
RUN_SENTINEL_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "run_id", "status", "attempt_id", "reason",
)
OBSERVATION_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "metric_id", "unit", "value", "derivation", "source_digest",
    "run_id", "attempt_id", "evidence_class", "availability", "reason", "is_assertion",
    "subject_id", "predicate", "value_type", "producer", "producer_ref", "input_refs",
    "input_coverage", "uncertainty", "assertion_status", "review_refs", "retention_refs",
)
RECOVERY_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "assessment_id", "run_id", "attempt_id", "predicate_results",
    "invariant_preserved", "availability", "observed_fault_point", "injection_confirmed",
    "harness_failed", "reason",
)
FAULT_EVENT_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "event_id", "fault_id", "run_id", "attempt_id",
    "injection_point", "confirmed",
)
FAULT_RECOVERY_ROW_KINDS: Tuple[str, ...] = ("FAULT_EVENT", "RECOVERY_ASSESSMENT")

CLOSED_OBJECT_FIELDS: Mapping[str, Tuple[str, ...]] = MappingProxyType({
    "manifest": MANIFEST_KEYS,
    "producer": PRODUCER_FIELDS,
    "policy_ref": POLICY_REF_FIELDS,
    "input_ref": INPUT_REF_FIELDS,
    "artifact": ARTIFACT_ENTRY_FIELDS,
})
"""The validator's declared closed-object structures (pinned to the schema document)."""

NON_OUTCOME_DISPOSITIONS: Tuple[Disposition, ...] = (
    Disposition.PRECONDITION_UNMET,
    Disposition.INVALID_PROTOCOL,
    Disposition.INSUFFICIENT_EVIDENCE,
)
"""The only dispositions admissible in a published pre-attempt blocked bundle."""

FAILURE_CODES: FrozenSet[str] = frozenset({
    "MISSING_ARTIFACT", "UNEXPECTED_ARTIFACT", "UNREFERENCED_ARTIFACT",
    "DUPLICATE_RESOLVED_PATH", "DUPLICATE_REF", "DUPLICATE_ID", "DANGLING_REFERENCE",
    "INVALID_PATH", "ABSOLUTE_PATH", "DOT_SEGMENT", "NON_NORMALIZED_PATH", "PATH_ESCAPE",
    "SYMLINK_NOT_REGULAR", "NON_REGULAR_FILE", "BUNDLE_ROOT_NOT_EMPTY",
    "DIGEST_MISMATCH", "REFERENCE_DIGEST_MISMATCH", "BYTE_COUNT_MISMATCH",
    "RECORD_COUNT_MISMATCH", "NON_CANONICAL_BYTES", "INVALID_PAYLOAD",
    "ATTEMPTS_FILE_EMPTY", "EMPTY_ARTIFACT_NOT_PERMITTED",
    "SENTINEL_MISSING", "SENTINEL_COUNT", "SENTINEL_ATTEMPT_ID_NOT_NULL",
    "SENTINEL_REASON_REQUIRED", "SENTINEL_VARIANT_CONFUSION", "SENTINEL_ID_COLLISION",
    "ATTEMPT_CONSERVATION_VIOLATION", "RUN_SENTINEL_WITH_STARTED_ATTEMPTS",
    "UNKNOWN_VARIANT", "RECORD_ID_MISMATCH",
    "INVALID_SCOPE", "MANIFEST_FIELD_MISMATCH", "ARTIFACT_ORDER_MISMATCH",
    "INVALID_MANIFEST_VALUE", "SCHEMA_VERSION_DISAGREEMENT", "ARTIFACT_TYPE_MISMATCH",
    "MEDIA_TYPE_MISMATCH", "POLICY_REF_MISSING", "POLICY_DECISION_NOT_ALLOW",
    "PREREGISTRATION_REF_MISSING", "IDENTITY_DRIFT", "EXCLUSION_NOT_PREREGISTERED",
    "PREREGISTRATION_NOT_SEALED", "BLOCKED_STATE_NOT_PERMITTED", "WIRE_TYPE_MISMATCH",
    "WORKLOAD_INVALID",
})
"""Every typed refusal code this module can raise (closed set)."""

class ArtifactError(ValueError):
    """Fail-closed refusal carrying one stable code from :data:`FAILURE_CODES`."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}" if detail else code)


# --------------------------------------------------------------------------- #
# Frozen manifest records
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ManifestProducer:
    """Deterministic, declared producer identity (never a pid, uuid or hostname)."""

    producer_id: str
    producer_kind: str
    producer_version: str
    execution_commit: str
    root_c_commit: str


@dataclass(frozen=True)
class PolicyRef:
    """One effective ALLOW policy reference for one governed payload artifact type."""

    artifact_type: str
    policy_decision_id: str
    decision: str
    policy_digest: str


@dataclass(frozen=True)
class InputRef:
    """One closed input reference: the sealed preregistration and the code identity."""

    ref_id: str
    path: str
    digest: str


@dataclass(frozen=True)
class ManifestArtifact:
    """One digest-bound payload reference, in the pinned canonical order."""

    path: str
    artifact_type: str
    schema_version: str
    media_type: str
    digest: str
    byte_count: int
    record_count: int


def _record_from_fields(value: Any, fields: Tuple[str, ...], label: str, code: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or set(value) != set(fields):
        raise ArtifactError(code, f"{label} must declare exactly {sorted(fields)}")
    return value


@dataclass(frozen=True)
class BundleManifest:
    """The Task-8 manifest record (eleven keys, no self-digest)."""

    schema_version: str
    record_type: str
    bundle_id: str
    run_id: str
    preregistration_id: str
    protocol_version: str
    scope: str
    producer: ManifestProducer
    policy_refs: Tuple[PolicyRef, ...]
    input_refs: Tuple[InputRef, ...]
    artifacts: Tuple[ManifestArtifact, ...]

    def to_record(self) -> Mapping[str, Any]:
        """The exact eleven-key JSON document written to ``bundle.json``."""
        return {
            "schema_version": self.schema_version,
            "record_type": self.record_type,
            "bundle_id": self.bundle_id,
            "run_id": self.run_id,
            "preregistration_id": self.preregistration_id,
            "protocol_version": self.protocol_version,
            "scope": self.scope,
            "producer": {
                "producer_id": self.producer.producer_id,
                "producer_kind": self.producer.producer_kind,
                "producer_version": self.producer.producer_version,
                "execution_commit": self.producer.execution_commit,
                "root_c_commit": self.producer.root_c_commit,
            },
            "policy_refs": [
                {
                    "artifact_type": item.artifact_type,
                    "policy_decision_id": item.policy_decision_id,
                    "decision": item.decision,
                    "policy_digest": item.policy_digest,
                }
                for item in self.policy_refs
            ],
            "input_refs": [
                {"ref_id": item.ref_id, "path": item.path, "digest": item.digest}
                for item in self.input_refs
            ],
            "artifacts": [
                {
                    "path": item.path,
                    "artifact_type": item.artifact_type,
                    "schema_version": item.schema_version,
                    "media_type": item.media_type,
                    "digest": item.digest,
                    "byte_count": item.byte_count,
                    "record_count": item.record_count,
                }
                for item in self.artifacts
            ],
        }


@dataclass(frozen=True)
class BundlePayload:
    """One declared payload: a canonical path plus its JSON value."""

    path: str
    value: Any
    wire_type: str = ""
    artifact_type: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.path, str) or not self.path.strip():
            raise ArtifactError("INVALID_PATH", repr(self.path))
        binding = SCHEMA_DISPATCH.get(self.path)
        if binding is not None:
            object.__setattr__(self, "wire_type", binding.wire_type)
            object.__setattr__(self, "artifact_type", binding.artifact_type)


@dataclass(frozen=True)
class BundleSource(EvidenceBundle):
    """Composite producer input: one frozen ``EvidenceBundle`` plus its sibling payloads.

    The frozen Task-8 signature is ``write_bundle(bundle: EvidenceBundle,
    bundle_root) -> BundleManifest``; a bare ``EvidenceBundle`` cannot express
    the preregistration, workload, fault/recovery and decision payloads, so the
    producer input is this ``EvidenceBundle`` subclass.
    """

    preregistration: Optional[SealedPreregistration] = None
    workload: Optional[Mapping[str, Any]] = None
    faults: Tuple[FaultEvent, ...] = ()
    recovery: Tuple[RecoveryAssessment, ...] = ()
    decision: Optional[DecisionResult] = None
    producer_id: str = ""
    producer_version: str = ""
    input_refs: Tuple[InputRef, ...] = ()
    payloads: Optional[Tuple[BundlePayload, ...]] = None


# --------------------------------------------------------------------------- #
# Small closed helpers
# --------------------------------------------------------------------------- #
def _nonblank(value: Any, label: str, code: str = "INVALID_MANIFEST_VALUE") -> str:
    if not isinstance(value, str) or not value.strip():
        raise ArtifactError(code, f"{label} must be a non-blank string")
    return value


def _opaque(value: Any, label: str, code: str = "INVALID_MANIFEST_VALUE") -> str:
    try:
        validate_opaque_id(value)
    except (TypeError, ValueError) as error:
        raise ArtifactError(code, f"{label}: {error}") from None
    return value


def _digest(value: Any, label: str, code: str = "INVALID_MANIFEST_VALUE") -> str:
    try:
        validate_digest(value)
    except (TypeError, ValueError) as error:
        raise ArtifactError(code, f"{label}: {error}") from None
    return value


def _count(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ArtifactError("INVALID_MANIFEST_VALUE", f"{label} must be a nonnegative integer")
    return value


def _check_path_form(path: Any) -> str:
    """Normalized POSIX relative member path only; fail closed on every other form."""
    if not isinstance(path, str) or path == "" or any(ch in path for ch in ("\x00", "\n", "\r")) \
            or "\\" in path:
        raise ArtifactError("INVALID_PATH", repr(path))
    if path.startswith("/"):
        raise ArtifactError("ABSOLUTE_PATH", path)
    if path == ".." or path.startswith("../"):
        raise ArtifactError("PATH_ESCAPE", path)
    segments = path.split("/")
    if ".." in segments:
        raise ArtifactError("DOT_SEGMENT", path)
    if path.startswith("./") or "." in segments or "" in segments:
        raise ArtifactError("NON_NORMALIZED_PATH", path)
    return path


def _check_declared_paths(paths: Sequence[Any], duplicate_code: str) -> None:
    """Duplicate-resolved-path first (subsumes non-normalized duplicates), then form."""
    seen = set()
    for path in paths:
        resolved = posixpath.normpath(path) if isinstance(path, str) else path
        if resolved in seen:
            raise ArtifactError(duplicate_code, f"duplicate resolved path {path!r}")
        seen.add(resolved)
    for path in paths:
        _check_path_form(path)


def _check_manifest_paths(paths: Sequence[Any]) -> None:
    """Member-path form first (so an escaping/dot path is never treated as a duplicate)."""
    for path in paths:
        _check_path_form(path)
    seen = set()
    for path in paths:
        resolved = posixpath.normpath(path)
        if resolved in seen:
            raise ArtifactError("DUPLICATE_REF", f"duplicate resolved path {path!r}")
        seen.add(resolved)


def _policy_allowed(payload: Mapping[str, Any]) -> bool:
    refs = payload.get("artifact_policy_refs") if isinstance(payload, Mapping) else None
    if not isinstance(refs, Mapping) or set(refs) != set(GOVERNED_ARTIFACT_TYPES):
        return False
    return all(
        isinstance(ref, Mapping)
        and set(ref) == {"decision", "decision_id"}
        and ref.get("decision") == POLICY_DECISION_ALLOW
        and isinstance(ref.get("decision_id"), str)
        and bool(ref["decision_id"].strip())
        for ref in refs.values()
    )


def _policy_digest(payload: Mapping[str, Any], artifact_type: str) -> str:
    return digest_bytes(canonical_bytes(payload["artifact_policy_refs"][artifact_type]))


def _blocked_state_permitted(payload: Mapping[str, Any]) -> bool:
    state = payload.get("blocked_pre_attempt_state") if isinstance(payload, Mapping) else None
    return isinstance(state, Mapping) and state.get("permitted") is True


def _assert_scope_closed(value: Any, label: str) -> None:
    """Every structural ``scope`` position anywhere in a payload must be synthetic_local."""
    if isinstance(value, Mapping):
        for key, item in value.items():
            if key == "scope" and item != MANIFEST_SCOPE:
                raise ArtifactError("INVALID_SCOPE", f"{label}.scope={item!r}")
            _assert_scope_closed(item, f"{label}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _assert_scope_closed(item, f"{label}[{index}]")


# --------------------------------------------------------------------------- #
# Row serialization (canonical JSONL rows carry a deterministic record_id)
# --------------------------------------------------------------------------- #
def attempt_document(record: AttemptRecord) -> Mapping[str, Any]:
    """Serialize one terminal ``AttemptRecord`` as the closed ATTEMPT variant."""
    if not isinstance(record, AttemptRecord):
        raise TypeError("attempt_document requires AttemptRecord")
    return {
        "record_id": record.attempt_id,
        "record_kind": "ATTEMPT",
        "run_id": record.run_id,
        "attempt_id": record.attempt_id,
        "process_id": record.process_id,
        "terminal_state": record.terminal_state.value,
        "validity": record.validity.value,
        "preregistration_id": record.preregistration_id,
        "exclusion_reason": record.exclusion_reason,
    }


def run_sentinel_document(reason: str, run_id: str) -> Mapping[str, Any]:
    """The one legal run-level sentinel row.

    ``record_id`` is the pinned literal ``run_sentinel`` and ``attempt_id`` is
    null -- the sentinel is NOT an ``AttemptRecord`` and no preregistered attempt
    may be fabricated.  It DOES carry ``run_id``: the sentinel names a run that
    never began an attempt, so it must say which run that was, and
    ``schemas/gate2/measurement.json``'s run-sentinel variant requires it.
    """
    _nonblank(reason, "run sentinel reason", code="SENTINEL_REASON_REQUIRED")
    _nonblank(run_id, "run sentinel run_id", code="SENTINEL_RUN_ID_REQUIRED")
    return {
        "record_id": RUN_SENTINEL_RECORD_ID,
        "record_kind": "RUN",
        "run_id": run_id,
        "status": RUN_SENTINEL_STATUS,
        "attempt_id": None,
        "reason": reason,
    }


def observation_document(row: MetricObservation) -> Mapping[str, Any]:
    """Serialize one ``MetricObservation`` as the closed OBSERVATION variant."""
    if not isinstance(row, MetricObservation):
        raise TypeError("observation_document requires MetricObservation")
    return {
        "record_id": opaque_id("observation", [row.run_id, row.attempt_id, row.metric_id]),
        "record_kind": OBSERVATION_RECORD_KIND,
        "metric_id": row.metric_id,
        "unit": row.unit,
        "value": row.value,
        "derivation": row.derivation,
        "source_digest": row.source_digest,
        "run_id": row.run_id,
        "attempt_id": row.attempt_id,
        "evidence_class": None if row.evidence_class is None else row.evidence_class.value,
        "availability": row.availability.value,
        "reason": row.reason,
        "is_assertion": row.is_assertion,
        "subject_id": row.subject_id,
        "predicate": row.predicate,
        "value_type": row.value_type,
        "producer": row.producer,
        "producer_ref": row.producer_ref,
        "input_refs": list(row.input_refs),
        "input_coverage": row.input_coverage,
        "uncertainty": row.uncertainty,
        "assertion_status": row.assertion_status,
        "review_refs": list(row.review_refs),
        "retention_refs": list(row.retention_refs),
    }


def recovery_document(item: RecoveryAssessment) -> Mapping[str, Any]:
    """Serialize one ``RecoveryAssessment`` as the closed RECOVERY_ASSESSMENT variant."""
    if not isinstance(item, RecoveryAssessment):
        raise TypeError("recovery_document requires RecoveryAssessment")
    return {
        "record_id": opaque_id("recovery", [item.run_id, item.attempt_id, item.assessment_id]),
        "record_kind": "RECOVERY_ASSESSMENT",
        "assessment_id": item.assessment_id,
        "run_id": item.run_id,
        "attempt_id": item.attempt_id,
        "predicate_results": [{"name": name, "result": bool(result)}
                              for name, result in item.predicate_results],
        "invariant_preserved": item.invariant_preserved,
        "availability": item.availability.value,
        "observed_fault_point": item.observed_fault_point,
        "injection_confirmed": item.injection_confirmed,
        "harness_failed": item.harness_failed,
        "reason": item.reason,
    }


def fault_event_document(event: FaultEvent) -> Mapping[str, Any]:
    """Serialize one ``FaultEvent`` as the closed FAULT_EVENT variant."""
    if not isinstance(event, FaultEvent):
        raise TypeError("fault_event_document requires FaultEvent")
    return {
        "record_id": opaque_id("fault", [event.run_id, event.attempt_id, event.event_id]),
        "record_kind": "FAULT_EVENT",
        "event_id": event.event_id,
        "fault_id": event.fault_id,
        "run_id": event.run_id,
        "attempt_id": event.attempt_id,
        "injection_point": event.injection_point,
        "confirmed": event.confirmed,
    }


def build_payloads(source: BundleSource) -> Tuple[BundlePayload, ...]:
    """Build the six declared payloads in the pinned canonical order."""
    if not isinstance(source, BundleSource):
        raise TypeError("source must be BundleSource")
    sealed = source.preregistration
    if not isinstance(sealed, SealedPreregistration):
        raise ArtifactError("PREREGISTRATION_NOT_SEALED", "a sealed preregistration is required")
    if not isinstance(source.workload, Mapping):
        raise ArtifactError("INVALID_PAYLOAD", "workload must be a JSON object")
    if not isinstance(source.decision, DecisionResult):
        raise ArtifactError("INVALID_PAYLOAD", "decision must be a DecisionResult")

    attempts = tuple(attempt_document(record) for record in source.attempt_records)
    if not attempts:
        permitted = _blocked_state_permitted(sealed.payload)
        if not permitted:
            raise ArtifactError(
                "BLOCKED_STATE_NOT_PERMITTED",
                "a pre-attempt blocked bundle requires blocked_pre_attempt_state.permitted=true; "
                "attempts.jsonl may never be empty",
            )
        reason = sealed.payload.get("blocked_pre_attempt_state", {}).get("reason")
        attempts = (
            run_sentinel_document(
                reason if isinstance(reason, str) else "",
                source.run_id,
            ),
        )

    recovery_rows = tuple(fault_event_document(item) for item in source.faults) + tuple(
        recovery_document(item) for item in source.recovery)
    values = {
        "preregistration.json": sealed.payload,
        "workload.json": source.workload,
        "attempts.jsonl": attempts,
        "observations.jsonl": tuple(observation_document(row) for row in source.metric_observations),
        "fault_recovery.jsonl": recovery_rows,
        "decision.json": decision_document(source.decision),
    }
    return tuple(
        BundlePayload(path, _sorted_rows(values[path]) if SCHEMA_DISPATCH[path].wire_type == "jsonl"
                      else values[path])
        for path in PAYLOAD_PATHS
    )


# --------------------------------------------------------------------------- #
# In-memory payload readers used by the tests and by the closed accounting rules
# --------------------------------------------------------------------------- #
def _payload_value(payloads: Any, path: str) -> Any:
    for item in payloads:
        if isinstance(item, BundlePayload) and item.path == path:
            return item.value
    return None


def _partition_attempt_rows(rows: Any) -> Tuple[Tuple[Mapping[str, Any], ...], Tuple[Mapping[str, Any], ...]]:
    sentinels, attempts = [], []
    for row in rows or ():
        if not isinstance(row, Mapping):
            raise ArtifactError("UNKNOWN_VARIANT", "attempts rows must be JSON objects")
        kind = row.get("record_kind")
        if kind == "RUN":
            sentinels.append(row)
        elif kind == "ATTEMPT":
            attempts.append(row)
        else:
            raise ArtifactError("UNKNOWN_VARIANT", f"unknown attempts record_kind {kind!r}")
    return tuple(sentinels), tuple(attempts)


def run_sentinel_rows(payloads: Any) -> Tuple[Mapping[str, Any], ...]:
    """The declared RUN sentinel rows, partitioned out and never counted as attempts."""
    return _partition_attempt_rows(_payload_value(payloads, "attempts.jsonl"))[0]


def attempt_population(payloads: Any) -> Tuple[AttemptRecord, ...]:
    """The retained ATTEMPT population only: sentinel rows contribute nothing."""
    return tuple(_attempt_from_row(row) for row in
                 _partition_attempt_rows(_payload_value(payloads, "attempts.jsonl"))[1])


def observation_rows(payloads: Any) -> Tuple[Mapping[str, Any], ...]:
    return tuple(_payload_value(payloads, "observations.jsonl") or ())


def fault_rows(payloads: Any) -> Tuple[Mapping[str, Any], ...]:
    return tuple(_payload_value(payloads, "fault_recovery.jsonl") or ())


def _decision_disposition(payloads: Any) -> Optional[str]:
    value = _payload_value(payloads, "decision.json")
    if isinstance(value, Mapping):
        return value.get("disposition")
    return None


def run_has_started(payloads: Any) -> bool:
    """The blueprint's cross-file "attempts have begun" predicate.

    True if any ATTEMPT row exists, OR any observation row exists, OR any
    fault/recovery row exists, OR the decision claims a disposition other than
    the three non-outcome dispositions.  Evaluated over the whole bundle so
    evidence cannot be hidden by moving it between payload files.
    """
    sentinels, attempts = _partition_attempt_rows(_payload_value(payloads, "attempts.jsonl"))
    if attempts:
        return True
    if observation_rows(payloads) or fault_rows(payloads):
        return True
    disposition = _decision_disposition(payloads)
    if disposition is None:
        return False
    return disposition not in {item.value for item in NON_OUTCOME_DISPOSITIONS}


def _attempt_from_row(row: Mapping[str, Any]) -> AttemptRecord:
    return AttemptRecord(
        row.get("run_id"), row.get("attempt_id"), row.get("process_id"),
        AttemptTerminalState(row.get("terminal_state")),
        ProtocolValidity(row.get("validity")),
        row.get("preregistration_id"), row.get("exclusion_reason"),
    )


# --------------------------------------------------------------------------- #
# Manifest construction and strict-closed validation
# --------------------------------------------------------------------------- #
def build_manifest(source: BundleSource, artifacts: Sequence[ManifestArtifact]) -> BundleManifest:
    """Build the manifest record from the sealed preregistration and payload digests."""
    if not isinstance(source, BundleSource):
        raise TypeError("source must be BundleSource")
    sealed = source.preregistration
    if not isinstance(sealed, SealedPreregistration):
        raise ArtifactError("PREREGISTRATION_NOT_SEALED", "a sealed preregistration is required")
    payload = sealed.payload
    producer = ManifestProducer(
        producer_id=source.producer_id,
        producer_kind=PRODUCER_KIND,
        producer_version=source.producer_version,
        execution_commit=payload["execution_commit"],
        root_c_commit=payload["root_c_commit"],
    )
    policy = tuple(
        PolicyRef(artifact_type=name, policy_decision_id=payload["artifact_policy_refs"][name]["decision_id"],
                  decision=POLICY_DECISION_ALLOW, policy_digest=_policy_digest(payload, name))
        for name in GOVERNED_PAYLOAD_ARTIFACT_TYPES
    )
    preregistration_bytes = canonical_bytes(payload)
    input_refs = (
        InputRef(PREREGISTRATION_INPUT_REF_ID, "preregistration.json",
                 digest_bytes(preregistration_bytes)),
        InputRef(CODE_IDENTITY_INPUT_REF_ID, CODE_IDENTITY_PATH, payload["execution_digest"]),
    ) + tuple(source.input_refs)
    return BundleManifest(
        schema_version=MANIFEST_SCHEMA_VERSION,
        record_type=MANIFEST_RECORD_TYPE,
        bundle_id=source.bundle_id,
        run_id=source.run_id,
        preregistration_id=source.preregistration_id,
        protocol_version=payload["protocol_version"],
        scope=MANIFEST_SCOPE,
        producer=producer,
        policy_refs=policy,
        input_refs=input_refs,
        artifacts=tuple(artifacts),
    )


def validate_manifest_record(record: Any) -> BundleManifest:
    """Dependency-free strict-closed validator for the eleven-key manifest (D-L-9)."""
    if isinstance(record, Mapping):
        forbidden = sorted(set(record) & MANIFEST_FORBIDDEN_KEYS)
        if forbidden:
            raise ArtifactError("MANIFEST_FIELD_MISMATCH",
                                f"digest-of-self keys are forbidden: {forbidden}")
    value = _record_from_fields(record, MANIFEST_KEYS, "manifest", "MANIFEST_FIELD_MISMATCH")
    if value["schema_version"] != MANIFEST_SCHEMA_VERSION \
            or value["record_type"] != MANIFEST_RECORD_TYPE:
        raise ArtifactError("SCHEMA_VERSION_DISAGREEMENT",
                            "manifest schema version or record type is not the trusted literal")
    if value["scope"] != MANIFEST_SCOPE:
        raise ArtifactError("INVALID_SCOPE", f"manifest scope {value['scope']!r}")

    producer = _record_from_fields(value["producer"], PRODUCER_FIELDS, "producer",
                                   "MANIFEST_FIELD_MISMATCH")
    if producer["producer_kind"] != PRODUCER_KIND:
        raise ArtifactError("INVALID_MANIFEST_VALUE", "producer_kind is not deterministic_tool")
    for commit in ("execution_commit", "root_c_commit"):
        if not isinstance(producer[commit], str) or len(producer[commit]) != 40 \
                or any(ch not in "0123456789abcdef" for ch in producer[commit]):
            raise ArtifactError("INVALID_MANIFEST_VALUE", f"{commit} must be 40 lowercase hex")

    policy_refs = value["policy_refs"]
    if isinstance(policy_refs, (str, bytes)) or not isinstance(policy_refs, (list, tuple)):
        raise ArtifactError("MANIFEST_FIELD_MISMATCH", "policy_refs must be a sequence")
    if tuple(item.get("artifact_type") for item in policy_refs
             if isinstance(item, Mapping)) != GOVERNED_PAYLOAD_ARTIFACT_TYPES \
            or len(policy_refs) != len(GOVERNED_PAYLOAD_ARTIFACT_TYPES):
        raise ArtifactError("POLICY_REF_MISSING",
                            "policy_refs must name every governed payload artifact type in order")
    parsed_policy = []
    for item in policy_refs:
        entry = _record_from_fields(item, POLICY_REF_FIELDS, "policy_ref", "MANIFEST_FIELD_MISMATCH")
        if entry["decision"] != POLICY_DECISION_ALLOW:
            raise ArtifactError("POLICY_DECISION_NOT_ALLOW",
                                f"{entry['artifact_type']} is not an effective ALLOW")
        _opaque(entry["policy_decision_id"], "policy_decision_id")
        _digest(entry["policy_digest"], "policy_digest")
        parsed_policy.append(PolicyRef(entry["artifact_type"], entry["policy_decision_id"],
                                       entry["decision"], entry["policy_digest"]))

    input_refs = value["input_refs"]
    if isinstance(input_refs, (str, bytes)) or not isinstance(input_refs, (list, tuple)):
        raise ArtifactError("MANIFEST_FIELD_MISMATCH", "input_refs must be a sequence")
    _check_declared_paths([item.get("path") for item in input_refs if isinstance(item, Mapping)],
                          "DUPLICATE_REF")
    parsed_inputs, ref_ids = [], []
    for item in input_refs:
        entry = _record_from_fields(item, INPUT_REF_FIELDS, "input_ref", "MANIFEST_FIELD_MISMATCH")
        _opaque(entry["ref_id"], "input_ref ref_id")
        _check_path_form(entry["path"])
        _digest(entry["digest"], "input_ref digest")
        ref_ids.append(entry["ref_id"])
        parsed_inputs.append(InputRef(entry["ref_id"], entry["path"], entry["digest"]))
    if len(set(ref_ids)) != len(ref_ids):
        raise ArtifactError("DUPLICATE_REF", "input_ref ref_id values must be unique")
    if PREREGISTRATION_INPUT_REF_ID not in ref_ids or CODE_IDENTITY_INPUT_REF_ID not in ref_ids:
        raise ArtifactError("PREREGISTRATION_REF_MISSING",
                            "input_refs must declare the sealed preregistration and the code identity")

    artifacts = value["artifacts"]
    if isinstance(artifacts, (str, bytes)) or not isinstance(artifacts, (list, tuple)):
        raise ArtifactError("MANIFEST_FIELD_MISMATCH", "artifacts must be a sequence")
    parsed_artifacts = []
    artifact_paths = []
    for index, item in enumerate(artifacts):
        entry = _record_from_fields(item, ARTIFACT_ENTRY_FIELDS, "artifact", "MANIFEST_FIELD_MISMATCH")
        path = _check_path_form(entry["path"])
        artifact_paths.append(path)
        expected_path = PAYLOAD_PATHS[index] if index < len(PAYLOAD_PATHS) else None
        if path != expected_path:
            raise ArtifactError("ARTIFACT_ORDER_MISMATCH",
                                f"artifact {index} must be {expected_path!r}, got {path!r}")
        binding = SCHEMA_DISPATCH[path]
        if entry["artifact_type"] != binding.artifact_type:
            raise ArtifactError("ARTIFACT_TYPE_MISMATCH", f"{path} artifact_type")
        if entry["schema_version"] != binding.schema_version:
            raise ArtifactError("SCHEMA_VERSION_DISAGREEMENT", f"{path} schema_version")
        if entry["media_type"] != binding.media_type:
            raise ArtifactError("MEDIA_TYPE_MISMATCH", f"{path} media_type")
        _digest(entry["digest"], "artifact digest")
        parsed_artifacts.append(ManifestArtifact(
            path, entry["artifact_type"], entry["schema_version"], entry["media_type"],
            entry["digest"], _count(entry["byte_count"], "byte_count"),
            _count(entry["record_count"], "record_count")))
    if len(set(artifact_paths)) != len(artifact_paths):
        raise ArtifactError("DUPLICATE_REF", "manifest artifact paths must be unique")
    if len(parsed_artifacts) != len(PAYLOAD_PATHS):
        raise ArtifactError("ARTIFACT_ORDER_MISMATCH",
                            "the manifest must list exactly the six payloads, in canonical order")

    return BundleManifest(
        schema_version=value["schema_version"],
        record_type=value["record_type"],
        bundle_id=_opaque(value["bundle_id"], "bundle_id"),
        run_id=_opaque(value["run_id"], "run_id"),
        preregistration_id=_opaque(value["preregistration_id"], "preregistration_id"),
        protocol_version=_nonblank(value["protocol_version"], "protocol_version"),
        scope=value["scope"],
        producer=ManifestProducer(producer["producer_id"], producer["producer_kind"],
                                 producer["producer_version"],
                                 producer["execution_commit"], producer["root_c_commit"]),
        policy_refs=tuple(parsed_policy),
        input_refs=tuple(parsed_inputs),
        artifacts=tuple(parsed_artifacts),
    )


# --------------------------------------------------------------------------- #
# Payload serialization / parsing
# --------------------------------------------------------------------------- #
def _sorted_rows(rows: Sequence[Mapping[str, Any]]) -> Tuple[Mapping[str, Any], ...]:
    """JSONL rows are ordered by and unique in ``record_id`` (canonical_jsonl contract)."""
    try:
        return tuple(sorted(rows, key=lambda row: row["record_id"]))
    except (KeyError, TypeError) as error:
        raise ArtifactError("INVALID_PAYLOAD", f"JSONL rows require a string record_id: {error}") from None


def _check_unique_record_ids(path: str, rows: Sequence[Mapping[str, Any]]) -> None:
    ids = [row.get("record_id") if isinstance(row, Mapping) else None for row in rows]
    if len(set(ids)) != len(ids):
        raise ArtifactError("DUPLICATE_ID", f"{path} record_id values must be unique")


def _serialize_payload(payload: BundlePayload) -> Tuple[bytes, int]:
    if not isinstance(payload, BundlePayload):
        raise ArtifactError("INVALID_PAYLOAD", "payloads must be BundlePayload")
    binding = SCHEMA_DISPATCH.get(payload.path)
    if binding is None:
        raise ArtifactError("UNEXPECTED_ARTIFACT", f"unknown payload path {payload.path!r}")
    if payload.wire_type and payload.wire_type != binding.wire_type:
        raise ArtifactError("WIRE_TYPE_MISMATCH", f"{payload.path} wire type")
    if binding.wire_type == "jsonl":
        rows = payload.value
        if isinstance(rows, (str, bytes)) or not isinstance(rows, (tuple, list)) \
                or any(not isinstance(row, Mapping) for row in rows):
            raise ArtifactError("INVALID_PAYLOAD", f"{payload.path} must be a sequence of objects")
        ordered = _sorted_rows(rows)
        _check_unique_record_ids(payload.path, ordered)
        try:
            return canonical_jsonl_bytes(ordered), len(ordered)
        except (TypeError, ValueError) as error:
            raise ArtifactError("INVALID_PAYLOAD", f"{payload.path}: {error}") from None
    if not isinstance(payload.value, Mapping):
        raise ArtifactError("INVALID_PAYLOAD", f"{payload.path} must be a JSON object")
    try:
        return canonical_bytes(payload.value), 1
    except (TypeError, ValueError) as error:
        raise ArtifactError("INVALID_PAYLOAD", f"{payload.path}: {error}") from None


def _parse_payload(path: str, raw: bytes) -> Any:
    binding = SCHEMA_DISPATCH[path]
    if binding.wire_type == "jsonl":
        if raw == b"":
            return []
        try:
            normalize_jsonl_bytes(raw)
        except (TypeError, ValueError) as error:
            raise ArtifactError("NON_CANONICAL_BYTES", f"{path}: {error}") from None
        return [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ArtifactError("NON_CANONICAL_BYTES", f"{path}: {error}") from None
    if not isinstance(parsed, Mapping):
        raise ArtifactError("INVALID_PAYLOAD", f"{path} must be a JSON object")
    if canonical_bytes(parsed) != raw:
        raise ArtifactError("NON_CANONICAL_BYTES", f"{path} is not canonical UTF-8 JSON")
    return parsed


# --------------------------------------------------------------------------- #
# The closed in-memory / on-disk semantic core
# --------------------------------------------------------------------------- #
def _declared_by_path(manifest: BundleManifest) -> Mapping[str, ManifestArtifact]:
    return {entry.path: entry for entry in manifest.artifacts}


def _validate_workload_document(value: Any, preregistration: Mapping[str, Any]) -> None:
    """Rebuild and compare the canonical workload before any bundle is published."""
    try:
        if not isinstance(value, Mapping) or set(value) != set(ROOT_C_DOCUMENT_FIELDS):
            raise ValueError("workload keys are not the closed document contract")
        bounds = value["dimension_bounds"]
        if not isinstance(bounds, Mapping) or not bounds:
            raise ValueError("dimension_bounds must be a nonempty object")
        triples = []
        for name in ROOT_C_DIMENSIONS:
            if name not in bounds:
                continue
            entry = bounds[name]
            if not isinstance(entry, Mapping) or set(entry) != {"minimum", "maximum"}:
                raise ValueError(f"invalid dimension bound: {name}")
            minimum, maximum = entry["minimum"], entry["maximum"]
            if any(not isinstance(item, int) or isinstance(item, bool) for item in (minimum, maximum)):
                raise ValueError(f"dimension bounds must be integers: {name}")
            triples.append((name, minimum, maximum))
        if set(bounds) != {name for name, _, _ in triples}:
            raise ValueError("workload has an undeclared dimension")
        seed = value["seed"]
        if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        spec = WorkloadSpec(
            workload_id=value["workload_id"], generator=value["generator"],
            generator_version=value["generator_version"], seed=seed,
            scenario=value["scenario"], dimension_bounds=tuple(triples),
        )
        parameters = value["parameters"]
        if not isinstance(parameters, Mapping):
            raise ValueError("parameters must be an object")
        requests = {name: parameters[name] for name, _, _ in triples if name in parameters}
        rebuilt = workload_document(build_workload(spec, requests=requests))
        if canonical_bytes(rebuilt) != canonical_bytes(dict(value)):
            raise ValueError("workload differs from its deterministic canonical derivation")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ArtifactError("WORKLOAD_INVALID", str(exc)) from exc
    for workload_field, prereg_field in (("generator", "workload_generator"),
                                          ("generator_version", "workload_version"),
                                          ("seed", "seed"), ("scenario", "scenario")):
        if value.get(workload_field) != preregistration.get(prereg_field):
            raise ArtifactError("IDENTITY_DRIFT",
                                f"workload.{workload_field} disagrees with sealed preregistration")


def _validate_bundle_members(raw_by_path: Mapping[str, bytes], manifest: BundleManifest) -> None:
    """Validate the six payload byte strings against the manifest and the frozen rules."""
    missing = [path for path in PAYLOAD_PATHS if path not in raw_by_path]
    if missing:
        raise ArtifactError("MISSING_ARTIFACT", f"payloads absent: {missing}")
    declared = _declared_by_path(manifest)

    preregistration_raw = raw_by_path["preregistration.json"]
    preregistration = _parse_payload("preregistration.json", preregistration_raw)
    permitted = _blocked_state_permitted(preregistration)

    parsed: dict = {}
    for path in PAYLOAD_PATHS:
        raw = raw_by_path[path]
        entry = declared[path]
        if raw == b"":
            if path == "attempts.jsonl":
                raise ArtifactError("ATTEMPTS_FILE_EMPTY", "attempts.jsonl may never be empty")
            if not permitted:
                raise ArtifactError(
                    "EMPTY_ARTIFACT_NOT_PERMITTED",
                    f"{path} may be empty only when the frozen blocked state is permitted",
                )
        parsed[path] = _parse_payload(path, raw)
        if digest_bytes(raw) != entry.digest:
            raise ArtifactError("DIGEST_MISMATCH", f"{path} digest")
        if len(raw) != entry.byte_count:
            raise ArtifactError("BYTE_COUNT_MISMATCH", f"{path} byte_count")
        record_count = len(parsed[path]) if SCHEMA_DISPATCH[path].wire_type == "jsonl" else 1
        if record_count != entry.record_count:
            raise ArtifactError("RECORD_COUNT_MISMATCH", f"{path} record_count")
    parsed["preregistration.json"] = preregistration
    _assert_scope_closed(parsed["workload.json"], "workload.json")
    _validate_workload_document(parsed["workload.json"], preregistration)
    _validate_semantics(parsed, manifest, digest_bytes(preregistration_raw))


def _validate_semantics(parsed: Mapping[str, Any], manifest: BundleManifest,
                        preregistration_digest: str) -> None:
    for path in PAYLOAD_PATHS:
        _assert_scope_closed(parsed[path], path)
    _assert_scope_closed(manifest.to_record(), "manifest")

    preregistration = parsed["preregistration.json"]
    if manifest.preregistration_id != preregistration.get("preregistration_id") \
            or manifest.protocol_version != preregistration.get("protocol_version"):
        raise ArtifactError("IDENTITY_DRIFT", "manifest identity disagrees with the preregistration")
    if manifest.producer.execution_commit != preregistration.get("execution_commit") \
            or manifest.producer.root_c_commit != preregistration.get("root_c_commit"):
        raise ArtifactError("IDENTITY_DRIFT", "producer commits disagree with the preregistration")
    if manifest.run_id not in (preregistration.get("expected_run_ids") or []):
        raise ArtifactError("IDENTITY_DRIFT", "manifest run_id is not a preregistered run id")
    if not _policy_allowed(preregistration):
        raise ArtifactError("POLICY_DECISION_NOT_ALLOW",
                            "publication requires an effective ALLOW for every governed artifact")

    for entry in manifest.policy_refs:
        policy_refs = preregistration.get("artifact_policy_refs")
        if not isinstance(policy_refs, Mapping) or entry.artifact_type not in policy_refs:
            raise ArtifactError("POLICY_REF_MISSING", f"{entry.artifact_type} has no policy ref")
        if entry.policy_decision_id != policy_refs[entry.artifact_type].get("decision_id"):
            raise ArtifactError("POLICY_DECISION_NOT_ALLOW",
                                f"{entry.artifact_type} policy decision id drifted")
        if entry.policy_digest != _policy_digest(preregistration, entry.artifact_type):
            raise ArtifactError("DIGEST_MISMATCH", f"{entry.artifact_type} policy digest")

    ref_by_id = {item.ref_id: item for item in manifest.input_refs}
    if ref_by_id[PREREGISTRATION_INPUT_REF_ID].digest != preregistration_digest:
        raise ArtifactError("REFERENCE_DIGEST_MISMATCH", "preregistration input ref digest")
    if ref_by_id[CODE_IDENTITY_INPUT_REF_ID].digest != preregistration.get("execution_digest"):
        raise ArtifactError("REFERENCE_DIGEST_MISMATCH", "code identity input ref digest")
    member_digests = {entry.path: entry.digest for entry in manifest.artifacts}
    for item in manifest.input_refs:
        if item.path in member_digests and item.digest != member_digests[item.path]:
            raise ArtifactError("REFERENCE_DIGEST_MISMATCH", f"{item.ref_id} names a bundle member")

    expected_attempt_ids = list(preregistration.get("expected_attempt_ids") or [])
    if RUN_SENTINEL_RECORD_ID in expected_attempt_ids:
        raise ArtifactError("SENTINEL_ID_COLLISION",
                            "no preregistered attempt id may equal the sentinel literal")
    sentinels, attempt_rows = _partition_attempt_rows(parsed["attempts.jsonl"])
    if len(sentinels) > 1:
        raise ArtifactError("SENTINEL_COUNT", "at most one run-level sentinel row is permitted")
    for row in sentinels:
        _validate_sentinel_row(row)
    if not sentinels and not attempt_rows:
        raise ArtifactError("SENTINEL_MISSING", "attempts.jsonl must never be empty")
    if sentinels and not expected_attempt_ids:
        raise ArtifactError("ATTEMPT_CONSERVATION_VIOLATION",
                            "a sentinel requires a non-empty preregistered attempt set")

    attempt_ids = []
    for row in attempt_rows:
        _validate_attempt_row(row, expected_attempt_ids, manifest,
                              preregistration.get("allowed_exclusions") or [])
        attempt_ids.append(row["attempt_id"])
    if len(set(attempt_ids)) != len(attempt_ids):
        raise ArtifactError("DUPLICATE_ID", "attempt ids must be unique")
    if attempt_ids and set(attempt_ids) != set(expected_attempt_ids):
        raise ArtifactError("ATTEMPT_CONSERVATION_VIOLATION",
                            "attempt rows must cover the preregistered attempt set exactly")

    observations = parsed["observations.jsonl"]
    cells = []
    for row in observations:
        _validate_observation_row(row, attempt_ids, set(ref_by_id), manifest)
        cells.append((row["run_id"], row["attempt_id"], row["metric_id"]))
    if len(set(cells)) != len(cells):
        raise ArtifactError("DUPLICATE_ID", "observation cells must be unique")

    for row in parsed["fault_recovery.jsonl"]:
        _validate_fault_row(row, attempt_ids, manifest)

    try:
        decision = validate_decision_document(parsed["decision.json"])
    except (TypeError, ValueError) as error:
        raise ArtifactError("UNKNOWN_VARIANT", f"decision document: {error}") from None
    if not set(decision.supporting_attempt_ids) <= set(attempt_ids):
        raise ArtifactError("DANGLING_REFERENCE",
                            "decision supporting attempt ids must exist in the bundle")

    if sentinels and (attempt_rows or observations or parsed["fault_recovery.jsonl"]
                      or decision.disposition not in NON_OUTCOME_DISPOSITIONS):
        raise ArtifactError("RUN_SENTINEL_WITH_STARTED_ATTEMPTS",
                            "a run-level sentinel cannot accompany started evidence")


def _validate_sentinel_row(row: Mapping[str, Any]) -> None:
    if row.get("record_kind") != "RUN":
        raise ArtifactError("UNKNOWN_VARIANT", "sentinel rows carry record_kind RUN")
    if row.get("attempt_id") is not None:
        raise ArtifactError("SENTINEL_ATTEMPT_ID_NOT_NULL", "the sentinel names no attempt")
    reason = row.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ArtifactError("SENTINEL_REASON_REQUIRED", "the sentinel requires a non-blank reason")
    if row.get("status") != RUN_SENTINEL_STATUS:
        raise ArtifactError("SENTINEL_VARIANT_CONFUSION", "the sentinel status is NOT_STARTED only")
    if row.get("record_id") != RUN_SENTINEL_RECORD_ID:
        raise ArtifactError("SENTINEL_VARIANT_CONFUSION",
                            f"the sentinel record_id is the literal {RUN_SENTINEL_RECORD_ID!r}")
    if set(row) != set(RUN_SENTINEL_ROW_FIELDS):
        raise ArtifactError("SENTINEL_VARIANT_CONFUSION",
                            f"the sentinel carries exactly {sorted(RUN_SENTINEL_ROW_FIELDS)}")


def _validate_attempt_row(row: Mapping[str, Any], expected_attempt_ids: Sequence[str],
                          manifest: BundleManifest, allowed_exclusions: Sequence[str]) -> None:
    if set(row) != set(ATTEMPT_ROW_FIELDS):
        raise ArtifactError("UNKNOWN_VARIANT", f"ATTEMPT rows carry exactly {sorted(ATTEMPT_ROW_FIELDS)}")
    try:
        record = _attempt_from_row(row)
    except (TypeError, ValueError) as error:
        raise ArtifactError("UNKNOWN_VARIANT", f"attempt row: {error}") from None
    if row["record_id"] != record.attempt_id:
        raise ArtifactError("RECORD_ID_MISMATCH", "an ATTEMPT record_id equals its attempt id")
    if record.attempt_id == RUN_SENTINEL_RECORD_ID:
        raise ArtifactError("SENTINEL_ID_COLLISION", "an attempt id may not equal the sentinel literal")
    if record.run_id != manifest.run_id:
        raise ArtifactError("IDENTITY_DRIFT", "attempt run_id must equal the manifest run_id")
    if record.attempt_id not in expected_attempt_ids:
        raise ArtifactError("ATTEMPT_CONSERVATION_VIOLATION",
                            f"{record.attempt_id} is not a preregistered attempt id")
    if record.terminal_state is AttemptTerminalState.EXCLUDED \
            and record.attempt_id not in allowed_exclusions:
        raise ArtifactError("EXCLUSION_NOT_PREREGISTERED",
                            "an EXCLUDED attempt must be frozen in allowed_exclusions")


def _validate_observation_row(row: Mapping[str, Any], attempt_ids: Sequence[str],
                              ref_ids: set, manifest: BundleManifest) -> None:
    if set(row) != set(OBSERVATION_ROW_FIELDS):
        raise ArtifactError("UNKNOWN_VARIANT",
                            f"OBSERVATION rows carry exactly {sorted(OBSERVATION_ROW_FIELDS)}")
    if row["record_kind"] != OBSERVATION_RECORD_KIND:
        raise ArtifactError("UNKNOWN_VARIANT", "observation rows carry record_kind OBSERVATION")
    values = {name: row[name] for name in OBSERVATION_ROW_FIELDS if name not in ("record_id", "record_kind")}
    values["availability"] = Availability(values["availability"])
    values["evidence_class"] = (None if values["evidence_class"] is None
                                else EvidenceClass(values["evidence_class"]))
    for name in ("input_refs", "review_refs", "retention_refs"):
        values[name] = tuple(values[name])
    try:
        observation = MetricObservation(**values)
    except (TypeError, ValueError) as error:
        raise ArtifactError("UNKNOWN_VARIANT", f"observation row: {error}") from None
    expected_id = opaque_id("observation", [observation.run_id, observation.attempt_id,
                                           observation.metric_id])
    if row["record_id"] != expected_id:
        raise ArtifactError("RECORD_ID_MISMATCH", "an observation record_id is not its cell identity")
    if observation.run_id != manifest.run_id:
        raise ArtifactError("IDENTITY_DRIFT", "observation run_id must equal the manifest run_id")
    if observation.attempt_id not in attempt_ids:
        raise ArtifactError("DANGLING_REFERENCE",
                            "an observation must name a retained attempt identity")
    if not set(observation.input_refs) <= ref_ids:
        raise ArtifactError("DANGLING_REFERENCE",
                            "assertion input refs must exist in the bundle input refs")


def _validate_fault_row(row: Mapping[str, Any], attempt_ids: Sequence[str],
                        manifest: BundleManifest) -> None:
    kind = row.get("record_kind")
    if kind == "FAULT_EVENT":
        if set(row) != set(FAULT_EVENT_ROW_FIELDS):
            raise ArtifactError("UNKNOWN_VARIANT", "FAULT_EVENT row key set")
        try:
            event = FaultEvent(row["event_id"], row["fault_id"], row["run_id"], row["attempt_id"],
                               row["injection_point"], row["confirmed"])
        except (TypeError, ValueError) as error:
            raise ArtifactError("UNKNOWN_VARIANT", f"fault event row: {error}") from None
        if row["record_id"] != opaque_id("fault", [event.run_id, event.attempt_id, event.event_id]):
            raise ArtifactError("RECORD_ID_MISMATCH", "a FAULT_EVENT record_id is not its identity")
        if event.run_id != manifest.run_id or event.attempt_id not in attempt_ids:
            raise ArtifactError("DANGLING_REFERENCE", "a fault event must name a retained attempt")
        return
    if kind == "RECOVERY_ASSESSMENT":
        if set(row) != set(RECOVERY_ROW_FIELDS):
            raise ArtifactError("UNKNOWN_VARIANT", "RECOVERY_ASSESSMENT row key set")
        try:
            item = RecoveryAssessment(
                row["assessment_id"], row["run_id"], row["attempt_id"],
                tuple((pair["name"], bool(pair["result"])) for pair in row["predicate_results"]),
                row["invariant_preserved"], Availability(row["availability"]),
                row["observed_fault_point"], row["injection_confirmed"], row["harness_failed"],
                row["reason"],
            )
        except (TypeError, ValueError, KeyError, IndexError) as error:
            raise ArtifactError("UNKNOWN_VARIANT", f"recovery row: {error}") from None
        if row["record_id"] != opaque_id("recovery", [item.run_id, item.attempt_id,
                                                      item.assessment_id]):
            raise ArtifactError("RECORD_ID_MISMATCH", "a RECOVERY_ASSESSMENT record_id is not its identity")
        if item.run_id != manifest.run_id or item.attempt_id not in attempt_ids:
            raise ArtifactError("DANGLING_REFERENCE", "a recovery record must name a retained attempt")
        return
    raise ArtifactError("UNKNOWN_VARIANT", f"unknown fault/recovery record_kind {kind!r}")


# --------------------------------------------------------------------------- #
# Directory-level fail-closed checks
# --------------------------------------------------------------------------- #
def _check_member_files(root: Path) -> None:
    if root.is_symlink() or not root.is_dir():
        raise ArtifactError("INVALID_PATH", f"{root} must be a real directory")
    listed = sorted(item.name for item in root.iterdir())
    missing = sorted(set(EXPECTED_BUNDLE_FILES) - set(listed))
    if missing:
        raise ArtifactError("MISSING_ARTIFACT", f"missing members: {missing}")
    unexpected = sorted(set(listed) - set(EXPECTED_BUNDLE_FILES))
    if unexpected:
        raise ArtifactError("UNEXPECTED_ARTIFACT", f"unexpected members: {unexpected}")
    root_resolved = root.resolve()
    for name in EXPECTED_BUNDLE_PATHS:
        member = root / name
        if member.is_symlink():
            raise ArtifactError("SYMLINK_NOT_REGULAR", f"{name} is a symlink")
        if not stat.S_ISREG(member.stat().st_mode):
            raise ArtifactError("NON_REGULAR_FILE", f"{name} is not a regular file")
        resolved = member.resolve(strict=True)
        if root_resolved != resolved.parent and root_resolved not in resolved.parents:
            raise ArtifactError("PATH_ESCAPE", f"{name} escapes the bundle root")


def validate_bundle_directory(bundle_root: Path) -> BundleManifest:
    """Re-read a serialized bundle and validate it fail-closed; returns the manifest.

    The producer is never trusted merely because it wrote the bytes: every digest,
    size, count, path, scope, identity, policy reference, population rule and
    discriminator is recomputed from the bytes re-read from disk at call time.
    """
    root = Path(bundle_root)
    _check_member_files(root)

    manifest_raw = (root / BUNDLE_MANIFEST_PATH).read_bytes()
    try:
        raw_record = json.loads(manifest_raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ArtifactError("NON_CANONICAL_BYTES", f"{BUNDLE_MANIFEST_PATH}: {error}") from None
    if not isinstance(raw_record, Mapping):
        raise ArtifactError("INVALID_PAYLOAD", "bundle.json must be a JSON object")
    if canonical_bytes(raw_record) != manifest_raw:
        raise ArtifactError("NON_CANONICAL_BYTES", "bundle.json is not canonical UTF-8 JSON")

    declared_paths = [entry.get("path") for entry in raw_record.get("artifacts", [])
                      if isinstance(entry, Mapping)]
    # path FORM is checked before any set comparison so an escaping or malformed
    # declared path is reported as PATH_ESCAPE / DOT_SEGMENT / ABSOLUTE_PATH /
    # NON_NORMALIZED_PATH / INVALID_PATH and is never resolved or opened.
    _check_manifest_paths(declared_paths)
    on_disk = [name for name in PAYLOAD_PATHS if (root / name).is_file()]
    if any(name not in declared_paths for name in on_disk):
        raise ArtifactError("UNREFERENCED_ARTIFACT",
                            "a payload exists on disk with no manifest reference")

    manifest = validate_manifest_record(raw_record)
    raw_by_path = {name: (root / name).read_bytes() for name in PAYLOAD_PATHS}
    _validate_bundle_members(raw_by_path, manifest)
    return manifest


def derive_bundle_digest(bundle_root: Path) -> str:
    """DERIVED reader-side bundle digest over the canonical seven-path bytes (D-L-6).

    Never stored in the bundle and never read from it: this is a pure function of
    the exact seven member bytes in canonical order.
    """
    root = Path(bundle_root)
    projection = [{"path": name, "digest": digest_bytes((root / name).read_bytes())}
                  for name in EXPECTED_BUNDLE_PATHS]
    return digest_bytes(canonical_bytes(projection))


# --------------------------------------------------------------------------- #
# Producer entry point
# --------------------------------------------------------------------------- #
def _prepare_root(root: Path) -> None:
    if root.exists():
        if not root.is_dir() or root.is_symlink():
            raise ArtifactError("BUNDLE_ROOT_NOT_EMPTY", f"{root} is not an empty directory")
        if any(root.iterdir()):
            raise ArtifactError("BUNDLE_ROOT_NOT_EMPTY", f"{root} is not empty")
        return
    root.mkdir(parents=True)


def write_bundle(bundle: Any, bundle_root: Path) -> BundleManifest:
    """Write exactly the seven canonical bundle members and return the manifest.

    Fail-closed order: every closed check runs in memory BEFORE any directory is
    created, and the written directory is then re-read and re-validated from its
    bytes.  A denied artifact policy raises the canonical in-memory
    ``PreconditionUnmetError`` and creates nothing.
    """
    if not isinstance(bundle, BundleSource):
        raise TypeError("write_bundle requires BundleSource (an EvidenceBundle carrying the "
                        "sealed preregistration, workload, recovery records and decision)")
    source = bundle
    sealed = source.preregistration
    if not isinstance(sealed, SealedPreregistration):
        raise ArtifactError("PREREGISTRATION_NOT_SEALED", "a sealed preregistration is required")
    if not _policy_allowed(sealed.payload):
        raise PreconditionUnmetError(
            "PRECONDITION_UNMET: an effective ALLOW decision is required for every governed "
            "artifact type; no governed bundle is written and no decision artifact is published")

    payloads = source.payloads if source.payloads is not None else build_payloads(source)
    _check_declared_paths([item.path for item in payloads], "DUPLICATE_RESOLVED_PATH")
    declared = [item.path for item in payloads]
    if sorted(declared) != sorted(PAYLOAD_PATHS):
        missing = sorted(set(PAYLOAD_PATHS) - set(declared))
        if missing:
            raise ArtifactError("MISSING_ARTIFACT", f"missing payloads: {missing}")
        raise ArtifactError("UNEXPECTED_ARTIFACT", f"unexpected payloads: "
                            f"{sorted(set(declared) - set(PAYLOAD_PATHS))}")

    raw_by_path, counts = {}, {}
    for path in PAYLOAD_PATHS:
        payload = next(item for item in payloads if item.path == path)
        raw_by_path[path], counts[path] = _serialize_payload(payload)

    artifacts = tuple(ManifestArtifact(
        path=path,
        artifact_type=SCHEMA_DISPATCH[path].artifact_type,
        schema_version=SCHEMA_DISPATCH[path].schema_version,
        media_type=SCHEMA_DISPATCH[path].media_type,
        digest=digest_bytes(raw_by_path[path]),
        byte_count=len(raw_by_path[path]),
        record_count=counts[path],
    ) for path in PAYLOAD_PATHS)

    manifest = validate_manifest_record(build_manifest(source, artifacts).to_record())
    _validate_bundle_members(raw_by_path, manifest)

    root = Path(bundle_root)
    _prepare_root(root)
    for path in PAYLOAD_PATHS:
        (root / path).write_bytes(raw_by_path[path])
    (root / BUNDLE_MANIFEST_PATH).write_bytes(canonical_bytes(manifest.to_record()))
    return validate_bundle_directory(root)


__all__ = [
    "ARTIFACT_ENTRY_FIELDS",
    "ATTEMPT_ROW_FIELDS",
    "ArtifactError",
    "BUNDLE_MANIFEST_PATH",
    "BundleManifest",
    "BundlePayload",
    "BundleSource",
    "CLOSED_OBJECT_FIELDS",
    "CODE_IDENTITY_INPUT_REF_ID",
    "EXPECTED_BUNDLE_FILES",
    "EXPECTED_BUNDLE_PATHS",
    "FAILURE_CODES",
    "FAULT_EVENT_ROW_FIELDS",
    "GOVERNED_ARTIFACT_TYPES",
    "GOVERNED_PAYLOAD_ARTIFACT_TYPES",
    "INPUT_REF_FIELDS",
    "JSONL_PAYLOAD_PATHS",
    "JSON_OBJECT_PAYLOAD_PATHS",
    "MANIFEST_FORBIDDEN_KEYS",
    "MANIFEST_KEYS",
    "MANIFEST_RECORD_TYPE",
    "MANIFEST_SCHEMA_VERSION",
    "MANIFEST_SCOPE",
    "ManifestArtifact",
    "ManifestProducer",
    "NON_OUTCOME_DISPOSITIONS",
    "OBSERVATION_RECORD_KIND",
    "OBSERVATION_ROW_FIELDS",
    "PAYLOAD_PATHS",
    "POLICY_REF_FIELDS",
    "PREREGISTRATION_INPUT_REF_ID",
    "PRODUCER_FIELDS",
    "PRODUCER_KIND",
    "PolicyRef",
    "RECOVERY_ROW_FIELDS",
    "RUN_SENTINEL_RECORD_ID",
    "RUN_SENTINEL_ROW_FIELDS",
    "RUN_SENTINEL_STATUS",
    "SCHEMA_DISPATCH",
    "InputRef",
    "SchemaBinding",
    "attempt_document",
    "attempt_population",
    "build_manifest",
    "build_payloads",
    "derive_bundle_digest",
    "fault_event_document",
    "fault_rows",
    "observation_document",
    "observation_rows",
    "recovery_document",
    "run_has_started",
    "run_sentinel_document",
    "run_sentinel_rows",
    "validate_bundle_directory",
    "validate_manifest_record",
    "write_bundle",
]

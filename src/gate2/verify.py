"""Task-9 independent Gate-2 evidence-bundle verifier (Root-L, WRITER lane T9).

``verify_bundle(bundle_root: Path) -> VerificationReport`` re-reads one serialized
bundle directory from disk and RECOMPUTES every property it reports.  It shares no
producer logic: the only ``gate2`` module it may import is ``gate2.contracts``, and
from it only the frozen closed classes (the result type and the closed vocabulary
enums) -- no function is imported or called.  The shared canonicalisation surface is
exactly ``gate0.canonical_json`` (``canonical_bytes``, ``canonical_jsonl``,
``normalize_jsonl_bytes``) and ``gate0.identity`` (``digest_bytes``,
``validate_digest``, ``validate_opaque_id``); ``_SHARED_PRIMITIVE_ALLOWLIST`` pins
that set by EQUALITY so widening it requires a reviewed edit.

Independence consequences that are deliberate, not incidental:

* ``_CANONICAL_BUNDLE_MEMBERS`` / ``_PAYLOAD_MEMBERS`` / ``_PATH_DISPATCH`` are this
  module's OWN literal allowlist.  The expected seven-path set, the canonical
  ``artifacts`` order, each member's artifact type, media type and trusted schema
  version are derived from that allowlist plus the frozen sealed preregistration --
  NEVER from the untrusted manifest.  A manifest-derived expectation cannot
  constrain an attacker who can rewrite the manifest (a pruned manifest that drops
  a payload reference and its file is perfectly self-consistent).
* The verifier holds its OWN copies of the closed decision vocabulary: the frozen
  ``rule_version`` literal, the closed reason-code set and reason grammar, the
  closed threshold-operator/direction map, the terminal-state, validity,
  availability and evidence-class value spaces, the six closed row key sets and the
  fourteen ``Disposition`` values.  Nothing is imported from ``gate2.decision``.
* The disposition is recomputed here through the SAME precedence the frozen reducer
  implements (level 1 policy/closure, level 2 identity, level 3 evidence
  sufficiency, level 4 outcome, level 5 causal classification, level 6 eligibility),
  from accounting the verifier derives itself from the serialized rows.
* No artifact-supplied schema path is ever opened: schema dispatch is a lookup in
  this module's allowlist, so a payload that carries ``schema_path`` (or any other
  undeclared key) is refused as an additional property.  The verifier opens no file
  other than the bundle members, and it never writes.

Every refusal is a stable machine-checkable ``CODE`` (optionally ``CODE: detail``)
in ``VerificationReport.failures``.  The report is returned to the caller and is
never written into the bundle.
"""

from __future__ import annotations

import json
import re
import stat
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

# --- shared primitives: pure canonicalisation/digest only (EQUALITY-pinned) --- #
from gate0.canonical_json import canonical_bytes, canonical_jsonl, normalize_jsonl_bytes
from gate0.identity import digest_bytes, validate_digest, validate_opaque_id

# --- frozen RESULT TYPE plus the closed vocabulary classes; CLASSES ONLY ------ #
from gate2.contracts import (
    AttemptTerminalState,
    Availability,
    Disposition,
    EvidenceClass,
    ProtocolValidity,
    Scope,
    VerificationReport,
)

_SHARED_PRIMITIVE_ALLOWLIST: Tuple[str, ...] = (
    "canonical_bytes",
    "canonical_jsonl",
    "normalize_jsonl_bytes",
    "digest_bytes",
    "validate_digest",
    "validate_opaque_id",
)
"""The ONLY names this module may import from ``gate0``/``gate2``.

The independence test asserts EQUALITY (never merely a subset) between the names
actually imported and this literal, so adding a seventh shared symbol -- the first
step toward importing producer logic -- fails a test and forces a reviewed widening.
"""

_CONTRACT_CLASS_ALLOWLIST: Tuple[str, ...] = (
    "AttemptTerminalState",
    "Availability",
    "Disposition",
    "EvidenceClass",
    "ProtocolValidity",
    "Scope",
    "VerificationReport",
)
"""The only names imported from ``gate2.contracts``; every one is asserted a CLASS."""

# --------------------------------------------------------------------------- #
# Verifier-internal path / schema-dispatch allowlist (NEVER the manifest)
# --------------------------------------------------------------------------- #
_MANIFEST_MEMBER = "bundle.json"

_CANONICAL_BUNDLE_MEMBERS: Tuple[str, ...] = (
    "preregistration.json",
    "workload.json",
    "attempts.jsonl",
    "observations.jsonl",
    "fault_recovery.jsonl",
    "decision.json",
    "bundle.json",
)
"""The exact seven members in the pinned canonical lifecycle order (decision D-L-8)."""

_PAYLOAD_MEMBERS: Tuple[str, ...] = _CANONICAL_BUNDLE_MEMBERS[:-1]
"""The six payloads: the same order restricted to everything but the manifest."""


class _MemberDispatch(tuple):
    """Immutable (artifact_type, schema_document, schema_version, media_type, wire_type)."""

    __slots__ = ()

    def __new__(cls, artifact_type, schema_document, schema_version, media_type, wire_type):
        return tuple.__new__(
            cls, (artifact_type, schema_document, schema_version, media_type, wire_type)
        )

    artifact_type = property(lambda self: self[0])
    schema_document = property(lambda self: self[1])
    schema_version = property(lambda self: self[2])
    media_type = property(lambda self: self[3])
    wire_type = property(lambda self: self[4])


_PATH_DISPATCH: Mapping[str, _MemberDispatch] = {
    "preregistration.json": _MemberDispatch(
        "preregistration", "preregistration.json", "gate2.preregistration.v1", "application/json",
        "json_object"),
    "workload.json": _MemberDispatch(
        "workload", "workload.json", "gate2.workload.v1", "application/json", "json_object"),
    "attempts.jsonl": _MemberDispatch(
        "attempts", "measurement.json", "gate2.measurement.v1", "application/x-ndjson", "jsonl"),
    "observations.jsonl": _MemberDispatch(
        "observations", "measurement.json", "gate2.measurement.v1", "application/x-ndjson", "jsonl"),
    "fault_recovery.jsonl": _MemberDispatch(
        "fault_recovery", "fault_recovery.json", "gate2.fault_recovery.v1", "application/x-ndjson",
        "jsonl"),
    "decision.json": _MemberDispatch(
        "decision", "decision.json", "gate2.decision.v1", "application/json", "json_object"),
    "bundle.json": _MemberDispatch(
        "manifest", "evidence_bundle.json", "gate2.evidence_bundle.v1", "application/json",
        "json_object"),
}
"""Trusted path -> artifact type / schema document / schema version / media type / wire type.

This is the verifier's own dispatch.  It is never selected by, or reconciled against,
an artifact-supplied path or schema path, and it is pinned to the producer dispatch
and to the checked-in schema documents by a structural test (never at runtime).
"""

_MANIFEST_KEYS: Tuple[str, ...] = (
    "schema_version", "record_type", "bundle_id", "run_id", "preregistration_id",
    "protocol_version", "scope", "producer", "policy_refs", "input_refs", "artifacts",
)
"""The exact eleven manifest keys, in the frozen order (ORDER equality, not set)."""

_MANIFEST_FORBIDDEN_KEYS = frozenset({
    "digest", "record_digest", "manifest_digest", "bundle_digest", "self_digest",
    "verified_at", "created_at", "timestamp", "verifier", "report", "valid",
})
"""Digest-of-self and verification-marker keys; every one is an unknown property (D-L-6)."""

_MANIFEST_SCHEMA_VERSION = "gate2.evidence_bundle.v1"
_MANIFEST_RECORD_TYPE = "gate2.evidence_bundle"
_MANIFEST_SCOPE = Scope.SYNTHETIC_LOCAL.value
_PRODUCER_KIND = "deterministic_tool"
_POLICY_DECISION_ALLOW = "ALLOW"
_PREREGISTRATION_INPUT_REF_ID = "preregistration_ref"
_CODE_IDENTITY_INPUT_REF_ID = "code_identity_ref"
_POLICY_REF_FIELDS: Tuple[str, ...] = (
    "artifact_type", "policy_decision_id", "decision", "policy_digest",
)
_PRODUCER_FIELDS: Tuple[str, ...] = (
    "producer_id", "producer_kind", "producer_version", "execution_commit", "root_c_commit",
)
_INPUT_REF_FIELDS: Tuple[str, ...] = ("ref_id", "path", "digest")
_ARTIFACT_ENTRY_FIELDS: Tuple[str, ...] = (
    "path", "artifact_type", "schema_version", "media_type", "digest", "byte_count",
    "record_count",
)

_GOVERNED_PAYLOAD_ARTIFACT_TYPES: Tuple[str, ...] = (
    "attempts", "decision", "fault_recovery", "observations", "preregistration", "workload",
)
"""The six governed payload artifact types, ordered by artifact_type for policy_refs."""

_GOVERNED_ARTIFACT_TYPES: Tuple[str, ...] = _GOVERNED_PAYLOAD_ARTIFACT_TYPES + ("bundle",)

# --------------------------------------------------------------------------- #
# Frozen preregistration contract (verifier's own copy)
# --------------------------------------------------------------------------- #
_PREREGISTRATION_REQUIRED_FIELDS: Tuple[str, ...] = (
    "schema_version", "protocol_version", "preregistration_id", "generation_id",
    "parent_generation_id", "execution_commit", "execution_digest", "root_c_commit",
    "workload_generator", "workload_version", "seed", "scenario", "fixture_digests",
    "dimension_bounds", "expected_run_ids", "expected_attempt_ids", "fresh_process_requirements",
    "fault_point", "fault_schedule", "fault_injection_confirmation", "metrics", "threshold",
    "threshold_rationale", "runtime_identity", "environment_identity", "configuration_identity",
    "resource_bounds", "artifact_policy_refs", "scope", "allowed_exclusions",
    "candidate_mechanisms", "blocked_pre_attempt_state",
)
"""The 32 required fields, including the two D-L-3 / D-L-4 additions."""

_METRIC_FIELDS: Tuple[str, ...] = (
    "metric_id", "unit", "derivation", "aggregation", "required", "denominator", "exclusions",
)
_CANDIDATE_MECHANISM_FIELDS: Tuple[str, ...] = (
    "mechanism_id", "cause_id", "addresses_metric_id", "description",
)
_BLOCKED_PRE_ATTEMPT_STATE_FIELDS: Tuple[str, ...] = ("permitted", "reason")
_POLICY_REF_ENTRY_FIELDS: Tuple[str, ...] = ("decision", "decision_id")
_THRESHOLD_FIELDS: Tuple[str, ...] = ("metric_id", "operator", "value")
_FAULT_CONFIRMATION_FIELDS: Tuple[str, ...] = ("required", "method")
_DIMENSION_BOUND_FIELDS: Tuple[str, ...] = ("minimum", "maximum")

# --------------------------------------------------------------------------- #
# Frozen decision contract (verifier's own copy; no import from gate2.decision)
# --------------------------------------------------------------------------- #
_RULE_VERSION = "gate2-decision-v1"
_DECISION_SCHEMA_VERSION = "1.0"
_DECISION_RECORD_TYPE = "DECISION"
_DECISION_DOCUMENT_FIELDS: Tuple[str, ...] = (
    "schema_version", "record_type", "rule_version", "validity", "disposition",
    "eligible_candidate_id", "reasons", "supporting_attempt_ids",
)
_REASON_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*(:[A-Za-z0-9_.:-]+)*$")
_REASON_CODES = frozenset({
    "PRECONDITION_POLICY_DENIED",
    "PRECONDITION_REQUIRED_MISSING",
    "INVALID_IDENTITY_DRIFT",
    "INVALID_POSTHOC_THRESHOLD",
    "INVALID_WRONG_FAULT_POINT",
    "INVALID_FIXTURE_TAMPER",
    "INVALID_MISSING_DIGEST",
    "INVALID_ARM_MISMATCH",
    "INVALID_HARNESS_MALFUNCTION",
    "INVALID_PROTOCOL_ACCOUNTING",
    "INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED",
    "INSUFFICIENT_REPETITIONS",
    "INSUFFICIENT_INDEPENDENCE",
    "INSUFFICIENT_DENOMINATOR",
    "INSUFFICIENT_FAILURE_ACCOUNTING",
    "OUTCOME_CLEAN_NEGATIVE",
    "OUTCOME_DEFICIT_REPRODUCED",
    "AMBIGUOUS_MIXED_BOUNDARY_DIRECTION",
    "AMBIGUOUS_CAUSE_NOT_UNIQUE",
    "AMBIGUOUS_MULTIPLE_MECHANISMS",
    "NO_MECHANISM_MAPPED",
    "ELIGIBLE_CANDIDATE_SUPPORTED",
    "DETAIL_METRIC",
    "DETAIL_ATTEMPT",
    "DETAIL_CAUSE",
    "DETAIL_MECHANISM",
})
_THRESHOLD_OPERATORS: Tuple[str, ...] = ("lt", "lte", "gt", "gte", "eq")
_DIRECTION_BY_OPERATOR: Mapping[str, str] = {
    "lt": "BELOW", "lte": "BELOW", "gt": "ABOVE", "gte": "ABOVE", "eq": "EXACT",
}
_MIN_INDEPENDENT_ATTEMPTS = 3
_INVALID_VALIDITY_DISPOSITIONS: Tuple[str, ...] = ("PRECONDITION_UNMET", "INVALID_PROTOCOL")
_NON_OUTCOME_DISPOSITIONS: Tuple[str, ...] = (
    "PRECONDITION_UNMET", "INVALID_PROTOCOL", "INSUFFICIENT_EVIDENCE",
)

# --------------------------------------------------------------------------- #
# Closed row key sets and value spaces (verifier's own copy)
# --------------------------------------------------------------------------- #
_ATTEMPT_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "run_id", "attempt_id", "process_id", "terminal_state",
    "validity", "preregistration_id", "exclusion_reason",
)
_RUN_SENTINEL_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "run_id", "status", "attempt_id", "reason",
)
_OBSERVATION_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "metric_id", "unit", "value", "derivation", "source_digest",
    "run_id", "attempt_id", "evidence_class", "availability", "reason", "is_assertion",
    "subject_id", "predicate", "value_type", "producer", "producer_ref", "input_refs",
    "input_coverage", "uncertainty", "assertion_status", "review_refs", "retention_refs",
)
_RECOVERY_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "assessment_id", "run_id", "attempt_id", "predicate_results",
    "invariant_preserved", "availability", "observed_fault_point", "injection_confirmed",
    "harness_failed", "reason",
)
_FAULT_EVENT_ROW_FIELDS: Tuple[str, ...] = (
    "record_id", "record_kind", "event_id", "fault_id", "run_id", "attempt_id",
    "injection_point", "confirmed",
)
_ROW_KINDS_BY_MEMBER: Mapping[str, Tuple[str, ...]] = {
    "attempts.jsonl": ("ATTEMPT", "RUN"),
    "observations.jsonl": ("OBSERVATION",),
    "fault_recovery.jsonl": ("FAULT_EVENT", "RECOVERY_ASSESSMENT"),
}
_RUN_SENTINEL_RECORD_ID = "run_sentinel"
_RUN_SENTINEL_STATUS = "NOT_STARTED"
_OBSERVATION_RECORD_KIND = "OBSERVATION"
# The four closed row value spaces are derived from the frozen classes themselves,
# so the verifier's copies cannot drift from gate2.contracts.
_TERMINAL_STATES: Tuple[str, ...] = tuple(member.value for member in AttemptTerminalState)
_VALIDITY_VALUES: Tuple[str, ...] = tuple(member.value for member in ProtocolValidity)
_AVAILABILITY_VALUES: Tuple[str, ...] = tuple(member.value for member in Availability)
_EVIDENCE_CLASSES: Tuple[str, ...] = tuple(member.value for member in EvidenceClass)
_ASSERTION_ENVELOPE_FIELDS: Tuple[str, ...] = (
    "subject_id", "predicate", "value_type", "producer", "producer_ref", "input_coverage",
    "uncertainty", "assertion_status",
)
_WORKLOAD_REQUIRED_FIELDS: Tuple[str, ...] = (
    "schema_version", "workload_id", "generator", "generator_version", "seed", "scenario",
    "scope", "dimension_bounds", "parameters", "sampling", "generation", "sources", "vectors",
    "queries", "observations", "identity_digest", "workload_digest",
)
_WORKLOAD_DIMENSION_ORDER: Tuple[str, ...] = (
    "source_count", "fixture_bytes", "source_revision", "source_order",
    "sampling_interval_ms", "sample_count", "vector_dimension", "committed_rows",
    "committed_bytes", "active_proportion_pct", "query_count", "top_k", "tie_count",
    "fault_repetitions", "observation_repetitions", "cache_warm_state",
)
_WORKLOAD_DIMENSION_LIMITS: Mapping[str, Tuple[int, int]] = {
    "source_count": (1, 8), "fixture_bytes": (0, 4096), "source_revision": (0, 16),
    "source_order": (0, 64), "sampling_interval_ms": (1, 1000), "sample_count": (0, 64),
    "vector_dimension": (1, 32), "committed_rows": (0, 64), "committed_bytes": (0, 65536),
    "active_proportion_pct": (0, 100), "query_count": (1, 16), "top_k": (1, 8),
    "tie_count": (0, 8), "fault_repetitions": (1, 3), "observation_repetitions": (1, 3),
    "cache_warm_state": (0, 1),
}
_WORKLOAD_SCENARIOS: Mapping[str, Tuple[str, str]] = {
    "unchanged_reindex": ("unchanged", "none"),
    "changed_source_reindex": ("changed_source", "none"),
    "failed_write": ("failed", "commit_boundary"),
    "partial_write": ("partial", "vector_append_boundary"),
    "retry_after_failure": ("retry", "post_commit_resume"),
}
_WORKLOAD_DERIVED_FIELDS: Tuple[str, ...] = (
    "active_rows", "cache_state", "fault_point", "fixture_digest_algorithm", "generation_id",
    "generator", "generator_version", "inactive_proportion_pct", "inactive_rows",
    "observation_environment", "observation_method", "process_state", "reindex_mode",
    "result_provenance", "sampling_span_ms", "scenario", "vector_dtype", "warm_state_boundary",
)
_PAYLOAD_SCHEMA_VERSIONS: Mapping[str, str] = {
    "preregistration.json": "1.0", "workload.json": "1.0", "decision.json": "1.0",
}
_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,127}$", re.ASCII)
_GIT_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$", re.ASCII)
_FIXTURE_KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", re.ASCII)
_BOUND_KEY_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$", re.ASCII)


class VerificationRefusal(Exception):
    """Internal fail-closed refusal carrying one stable machine-checkable code."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}" if detail else code)

    @property
    def message(self) -> str:
        return f"{self.code}: {self.detail}" if self.detail else self.code


# --------------------------------------------------------------------------- #
# Public entry points
# --------------------------------------------------------------------------- #
# Public entry points
# --------------------------------------------------------------------------- #
def verified_bundle_digest(bundle_root: Path) -> str:
    """DERIVED reader-side bundle digest over the canonical-order {path,digest} set.

    Never stored in, and never read from, the bundle (decision D-L-6): this is a pure
    function of the exact seven member bytes in canonical order, and it is the only
    place a bundle-level digest exists.
    """
    root = Path(bundle_root)
    projection = []
    for name in _CANONICAL_BUNDLE_MEMBERS:
        member = root / name
        if member.is_symlink() or not member.is_file():
            raise VerificationRefusal("BUNDLE_DIGEST_MEMBER_NOT_REGULAR", name)
        projection.append({"path": name, "digest": digest_bytes(member.read_bytes())})
    return digest_bytes(canonical_bytes(projection))


# --------------------------------------------------------------------------- #
# Small fail-closed helpers
# --------------------------------------------------------------------------- #
def _refuse(failures: List[str], code: str, detail: str = "") -> None:
    message = f"{code}: {detail}" if detail else code
    if message not in failures:
        failures.append(message)


def _report(failures: List[str], disposition: Optional[Disposition] = None,
            protocol: Optional[ProtocolValidity] = None,
            eligible: Optional[str] = None) -> VerificationReport:
    unique: List[str] = []
    for failure in failures:
        if failure not in unique:
            unique.append(failure)
    return VerificationReport(
        valid=not unique,
        protocol_validity=protocol if protocol is not None else ProtocolValidity.INVALID,
        recomputed_disposition=disposition,
        eligible_candidate_id=eligible,
        failures=tuple(unique),
    )


def _digest(label: str, value: Any, failures: List[str]) -> bool:
    try:
        validate_digest(value)
        return True
    except (TypeError, ValueError):
        _refuse(failures, "INVALID_DIGEST", label)
        return False


def _opaque(label: str, value: Any, failures: List[str]) -> bool:
    try:
        validate_opaque_id(value)
        return True
    except (TypeError, ValueError):
        _refuse(failures, "INVALID_OPAQUE_ID", label)
        return False


def _nonneg_int(label: str, value: Any, failures: List[str]) -> bool:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        _refuse(failures, "MANIFEST_FIELD_MISMATCH", f"{label} must be a nonnegative integer")
        return False
    return True


def _path_form(name: Any, failures: List[str]) -> bool:
    """Normalized POSIX relative path only; never resolved and never opened here."""
    if not isinstance(name, str) or name == "" or any(ch in name for ch in ("\x00", "\n", "\r")) \
            or "\\" in name:
        _refuse(failures, "INVALID_PATH", repr(name))
        return False
    if name.startswith("/"):
        _refuse(failures, "ABSOLUTE_PATH", name)
        return False
    if name == ".." or name.startswith("../"):
        _refuse(failures, "PATH_ESCAPE", name)
        return False
    segments = name.split("/")
    if ".." in segments:
        _refuse(failures, "DOT_SEGMENT", name)
        return False
    if name.startswith("./") or "." in segments or "" in segments:
        _refuse(failures, "NON_NORMALIZED_PATH", name)
        return False
    return True


def _read_member(root: Path, name: str, failures: List[str]) -> Optional[bytes]:
    """lstat-first member read: symlinks, directories, FIFOs and devices never opened."""
    member = root / name
    if member.is_symlink():
        _refuse(failures, "SYMLINK_NOT_REGULAR", name)
        return None
    try:
        info = member.stat()
    except OSError as error:
        _refuse(failures, "MISSING_ARTIFACT", f"{name}: {type(error).__name__}")
        return None
    if not stat.S_ISREG(info.st_mode):
        _refuse(failures, "PAYLOAD_PATH_IS_DIRECTORY" if stat.S_ISDIR(info.st_mode)
                else "NON_REGULAR_FILE", name)
        return None
    try:
        resolved = member.resolve(strict=True)
        root_resolved = root.resolve()
    except OSError as error:
        _refuse(failures, "PATH_UNRESOLVABLE", f"{name}: {type(error).__name__}")
        return None
    if root_resolved != resolved.parent and root_resolved not in resolved.parents:
        _refuse(failures, "PATH_ESCAPE", name)
        return None
    try:
        return member.read_bytes()
    except OSError as error:
        _refuse(failures, "UNREADABLE_MEMBER", f"{name}: {type(error).__name__}")
        return None


def _decode_object(name: str, raw: bytes, failures: List[str]) -> Optional[Mapping[str, Any]]:
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        _refuse(failures, "NON_CANONICAL_BYTES", name)
        return None
    if not isinstance(value, Mapping):
        _refuse(failures, "INVALID_PAYLOAD", f"{name} must be a JSON object")
        return None
    try:
        canonical = canonical_bytes(value)
    except (TypeError, ValueError):
        _refuse(failures, "NON_CANONICAL_BYTES", name)
        return None
    if canonical != raw:
        _refuse(failures, "NON_CANONICAL_BYTES", name)
        return None
    return value


def _decode_rows(name: str, raw: bytes, failures: List[str]) -> Optional[List[Any]]:
    if raw == b"":
        return []
    try:
        normalize_jsonl_bytes(raw)
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
        if canonical_jsonl(rows).encode("utf-8") != raw:
            raise ValueError("JSONL is not the canonical form of its own rows")
    except (UnicodeDecodeError, ValueError, TypeError):
        _refuse(failures, "NON_CANONICAL_BYTES", name)
        return None
    if any(not isinstance(row, Mapping) for row in rows):
        _refuse(failures, "INVALID_PAYLOAD", f"{name} rows must be JSON objects")
        return None
    return rows


# --------------------------------------------------------------------------- #
# Scope closure (structural, closed; free text can neither supply nor upgrade it)
# --------------------------------------------------------------------------- #
_FORBIDDEN_SCOPE_LITERALS = frozenset({
    "archive", "real_archive", "production", "production_ready", "protected_archive",
    "adopted", "approved_for_production",
})


_SCHEMA_POINTER_KEYS = frozenset({
    "schema_path", "schema_document", "schema_file", "schema_ref", "schema_id", "schema",
    "$schema", "json_schema", "validator_schema",
})


def _refuse_artifact_supplied_schemas(value: Any, label: str, failures: List[str]) -> None:
    """No artifact may name a schema: dispatch is a verifier-internal allowlist."""
    if isinstance(value, Mapping):
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in _SCHEMA_POINTER_KEYS:
                _refuse(failures, "SCHEMA_PATH_ARTIFACT_SUPPLIED", f"{label}.{key}={item!r}")
            _refuse_artifact_supplied_schemas(item, f"{label}.{key}", failures)
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _refuse_artifact_supplied_schemas(item, f"{label}[{index}]", failures)


def _scan_scope_closed(value: Any, label: str, failures: List[str]) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            lowered = str(key).lower()
            if lowered == "scope" or lowered.endswith("scope"):
                if item != _MANIFEST_SCOPE:
                    _refuse(failures, "SCOPE_NOT_SYNTHETIC_LOCAL", f"{label}.{key}={item!r}")
            elif ("media" in lowered or "provenance" in lowered or "archive" in lowered) \
                    and isinstance(item, str) and item.lower() in _FORBIDDEN_SCOPE_LITERALS:
                _refuse(failures, "SCOPE_NOT_SYNTHETIC_LOCAL", f"{label}.{key}={item!r}")
            _scan_scope_closed(item, f"{label}.{key}", failures)
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _scan_scope_closed(item, f"{label}[{index}]", failures)


# --------------------------------------------------------------------------- #
# Strict-closed payload validators (verifier-owned field sets and value spaces)
# --------------------------------------------------------------------------- #
def _policy_allowed(payload: Any) -> bool:
    if not isinstance(payload, Mapping):
        return False
    refs = payload.get("artifact_policy_refs")
    if not isinstance(refs, Mapping) or set(refs) != set(_GOVERNED_ARTIFACT_TYPES):
        return False
    return all(
        isinstance(ref, Mapping)
        and set(ref) == set(_POLICY_REF_ENTRY_FIELDS)
        and ref.get("decision") == _POLICY_DECISION_ALLOW
        and isinstance(ref.get("decision_id"), str) and bool(ref["decision_id"].strip())
        for ref in refs.values()
    )


def _blocked_state_permitted(payload: Any) -> bool:
    if not isinstance(payload, Mapping):
        return False
    state = payload.get("blocked_pre_attempt_state")
    return isinstance(state, Mapping) and state.get("permitted") is True


def _validate_preregistration(payload: Any, failures: List[str]) -> None:
    if not isinstance(payload, Mapping):
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "not a JSON object")
        return
    keys = set(payload)
    required = set(_PREREGISTRATION_REQUIRED_FIELDS)
    if keys != required:
        _refuse(failures, "PREREGISTRATION_FIELD_MISMATCH",
                f"missing={sorted(required - keys)} unknown={sorted(keys - required)}")
    if payload.get("schema_version") != _PAYLOAD_SCHEMA_VERSIONS["preregistration.json"]:
        _refuse(failures, "SCHEMA_VERSION_UNTRUSTED",
                f"preregistration.json schema_version={payload.get('schema_version')!r}")
    if payload.get("scope") != _MANIFEST_SCOPE:
        _refuse(failures, "SCOPE_NOT_SYNTHETIC_LOCAL", f"preregistration scope={payload.get('scope')!r}")
    for field in ("protocol_version", "preregistration_id", "generation_id", "workload_generator",
                  "workload_version", "scenario", "fault_point", "fault_schedule",
                  "threshold_rationale"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", field)
    for field in ("preregistration_id", "generation_id"):
        _opaque(field, payload.get(field), failures)
    parent = payload.get("parent_generation_id")
    if parent is not None:
        _opaque("parent_generation_id", parent, failures)
    for field in ("execution_commit", "root_c_commit"):
        value = payload.get(field)
        if not isinstance(value, str) or _GIT_SHA_PATTERN.fullmatch(value) is None:
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} must be 40 lowercase hex")
    _digest("execution_digest", payload.get("execution_digest"), failures)
    seed = payload.get("seed")
    if isinstance(seed, bool) or not isinstance(seed, int):
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "seed must be an integer")

    fixtures = payload.get("fixture_digests")
    if not isinstance(fixtures, Mapping) or not fixtures:
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "fixture_digests must be a nonempty object")
    else:
        for key, value in fixtures.items():
            if not isinstance(key, str) or _FIXTURE_KEY_PATTERN.fullmatch(key) is None:
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"fixture_digests key {key!r}")
            _digest(f"fixture_digests[{key}]", value, failures)

    for field in ("dimension_bounds", "resource_bounds"):
        bounds = payload.get(field)
        if not isinstance(bounds, Mapping) or not bounds:
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} must be a nonempty object")
            continue
        for key, value in bounds.items():
            if not isinstance(key, str) or _BOUND_KEY_PATTERN.fullmatch(key) is None:
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} key {key!r}")
            if field == "dimension_bounds":
                if not isinstance(value, Mapping) or set(value) != set(_DIMENSION_BOUND_FIELDS) \
                        or any(isinstance(value.get(k), bool) or not isinstance(value.get(k), int)
                               or value.get(k) < 0 for k in _DIMENSION_BOUND_FIELDS) \
                        or value.get("maximum") < value.get("minimum"):
                    _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field}.{key}")
            elif isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field}.{key}")

    expected_attempts = payload.get("expected_attempt_ids")
    expected_runs = payload.get("expected_run_ids")
    for field, values in (("expected_attempt_ids", expected_attempts), ("expected_run_ids", expected_runs)):
        if not isinstance(values, (list, tuple)) or not values \
                or any(not isinstance(item, str) for item in values) \
                or len(set(values)) != len(values):
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} must list unique identities")
            continue
        for item in values:
            _opaque(f"{field} entry", item, failures)
    fresh = payload.get("fresh_process_requirements")
    if not isinstance(fresh, Mapping) or (isinstance(expected_attempts, (list, tuple))
                                          and set(fresh) != set(expected_attempts)) \
            or any(not isinstance(item, bool) for item in fresh.values()):
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID",
                "fresh_process_requirements must declare every expected attempt")

    metrics = payload.get("metrics")
    metric_ids: List[str] = []
    if not isinstance(metrics, (list, tuple)) or not metrics:
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "metrics must be a nonempty sequence")
    else:
        for metric in metrics:
            if not isinstance(metric, Mapping) or set(metric) != set(_METRIC_FIELDS):
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "each metric is closed")
                continue
            for field in ("metric_id", "unit", "derivation", "aggregation", "denominator"):
                if not isinstance(metric.get(field), str) or not metric[field].strip():
                    _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"metric {field}")
            if not isinstance(metric.get("required"), bool):
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "metric required")
            exclusions = metric.get("exclusions")
            if not isinstance(exclusions, (list, tuple)) or len(set(map(str, exclusions))) != len(exclusions):
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "metric exclusions")
            if _normalize_denominator(metric.get("denominator")) not in _DENOMINATOR_SELECTORS:
                _refuse(failures, "UNPREREGISTERED_DENOMINATOR", str(metric.get("denominator")))
            metric_ids.append(metric.get("metric_id"))
        if len(set(metric_ids)) != len(metric_ids):
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "metric IDs must be unique")

    threshold = payload.get("threshold")
    if not isinstance(threshold, Mapping) or set(threshold) != set(_THRESHOLD_FIELDS) \
            or threshold.get("metric_id") not in metric_ids \
            or threshold.get("operator") not in _THRESHOLD_OPERATORS \
            or isinstance(threshold.get("value"), bool) \
            or not isinstance(threshold.get("value"), (int, float)):
        _refuse(failures, "INVALID_POSTHOC_THRESHOLD", "threshold must bind a preregistered metric")

    confirmation = payload.get("fault_injection_confirmation")
    if not isinstance(confirmation, Mapping) or set(confirmation) != set(_FAULT_CONFIRMATION_FIELDS) \
            or not isinstance(confirmation.get("required"), bool) \
            or not isinstance(confirmation.get("method"), str) or not confirmation["method"].strip():
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "fault_injection_confirmation")

    for field in ("runtime_identity", "environment_identity", "configuration_identity"):
        identity = payload.get(field)
        if not isinstance(identity, Mapping) or not identity:
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} must be a nonempty object")
            continue
        for key, value in identity.items():
            if not isinstance(key, str) or not key.strip():
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field} key")
            elif isinstance(value, Mapping):
                if set(value) != {"availability", "reason"} or value.get("availability") != "NOT_OBSERVED" \
                        or not isinstance(value.get("reason"), str) or not value["reason"].strip():
                    _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field}.{key}")
            elif not isinstance(value, str) or not value.strip():
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", f"{field}.{key}")

    mechanisms = payload.get("candidate_mechanisms")
    if not isinstance(mechanisms, (list, tuple)):
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "candidate_mechanisms must be a list")
    else:
        mechanism_ids = []
        for mechanism in mechanisms:
            if not isinstance(mechanism, Mapping) \
                    or set(mechanism) != set(_CANDIDATE_MECHANISM_FIELDS) \
                    or any(not isinstance(mechanism.get(field), str) or not mechanism[field].strip()
                           for field in _CANDIDATE_MECHANISM_FIELDS):
                _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "candidate mechanism record")
                continue
            mechanism_ids.append(mechanism["mechanism_id"])
        if len(set(mechanism_ids)) != len(mechanism_ids):
            _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "mechanism IDs must be unique")

    state = payload.get("blocked_pre_attempt_state")
    if not isinstance(state, Mapping) or set(state) != set(_BLOCKED_PRE_ATTEMPT_STATE_FIELDS) \
            or not isinstance(state.get("permitted"), bool) \
            or not isinstance(state.get("reason"), str) or not state["reason"].strip():
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID", "blocked_pre_attempt_state")

    refs = payload.get("artifact_policy_refs")
    if not _policy_allowed(payload):
        _refuse(failures, "POLICY_DENIED_ARTIFACT_PUBLISHED",
                "publication requires an effective ALLOW for every governed artifact type")

    exclusions = payload.get("allowed_exclusions")
    if not isinstance(exclusions, (list, tuple)) \
            or len(set(map(str, exclusions))) != len(exclusions) \
            or (isinstance(expected_attempts, (list, tuple))
                and any(item not in expected_attempts for item in exclusions)):
        _refuse(failures, "PREREGISTRATION_FIELD_INVALID",
                "allowed_exclusions must be a unique subset of the expected attempts")


def _workload_bytes(label: bytes, length: int) -> bytes:
    result = bytearray()
    counter = 0
    while len(result) < length:
        result.extend(bytes.fromhex(digest_bytes(label + counter.to_bytes(8, "big"))))
        counter += 1
    return bytes(result[:length])


def _workload_int(label: bytes, minimum: int, maximum: int) -> int:
    if minimum == maximum:
        return minimum
    return minimum + int.from_bytes(_workload_bytes(label, 8), "big") % (maximum - minimum + 1)


def _workload_dimension_label(spec: Mapping[str, Any], name: str, minimum: int, maximum: int) -> bytes:
    return canonical_bytes({
        "kind": "dimension", "workload_id": spec["workload_id"], "generator": spec["generator"],
        "generator_version": spec["generator_version"], "seed": spec["seed"],
        "dimension": name, "minimum": minimum, "maximum": maximum,
    })


def _derive_workload_document(value: Mapping[str, Any]) -> Mapping[str, Any]:
    """Verifier-owned re-derivation of Gate-2 workload semantics and both digests."""
    bounds_doc = value["dimension_bounds"]
    if not isinstance(bounds_doc, Mapping) or not bounds_doc:
        raise ValueError("dimension_bounds must be a nonempty object")
    if set(bounds_doc) - set(_WORKLOAD_DIMENSION_ORDER):
        raise ValueError("undeclared workload dimension")
    triples = []
    for name in _WORKLOAD_DIMENSION_ORDER:
        if name not in bounds_doc:
            continue
        bound = bounds_doc[name]
        if not isinstance(bound, Mapping) or set(bound) != {"minimum", "maximum"}:
            raise ValueError(f"invalid dimension bound {name}")
        lower, upper = bound["minimum"], bound["maximum"]
        if any(not isinstance(item, int) or isinstance(item, bool) for item in (lower, upper)):
            raise ValueError(f"dimension bounds must be integers: {name}")
        hard_lower, hard_upper = _WORKLOAD_DIMENSION_LIMITS[name]
        if lower < hard_lower or upper > hard_upper or lower > upper:
            raise ValueError(f"dimension bounds exceed the declared bounded scale: {name}")
        triples.append((name, lower, upper))
    required_dimensions = set(_WORKLOAD_DIMENSION_ORDER[:-1])
    if not required_dimensions <= set(bounds_doc):
        raise ValueError("required dimension bounds are missing")

    for field in ("workload_id", "generator", "generator_version", "scenario"):
        if not isinstance(value.get(field), str) or not value[field].strip():
            raise ValueError(f"{field} must be a nonempty string")
    seed = value.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if value.get("scope") != "synthetic_local":
        raise ValueError("scope must be synthetic_local")
    if value["scenario"] not in _WORKLOAD_SCENARIOS:
        raise ValueError("scenario is not in the frozen scenario vocabulary")

    spec = {
        "workload_id": value["workload_id"], "generator": value["generator"],
        "generator_version": value["generator_version"], "seed": seed,
        "scenario": value["scenario"], "dimension_bounds": tuple(triples),
    }
    identity = digest_bytes(canonical_bytes(spec))
    declared = {name: (lower, upper) for name, lower, upper in triples}
    values: Dict[str, int] = {}
    for name in _WORKLOAD_DIMENSION_ORDER:
        if name not in declared:
            continue
        lower, upper = declared[name]
        if name == "fixture_bytes":
            # The fixture dimension's upper draw is capped by the total fixture budget.
            source_lower, source_upper = declared["source_count"]
            source_count = values.get("source_count")
            if source_count is None:
                lower_s, upper_s = declared["source_count"]
                source_count = _workload_int(_workload_dimension_label(spec, "source_count", lower_s, upper_s),
                                             lower_s, upper_s)
                values["source_count"] = source_count
            upper = min(upper, 16384 // max(source_count, 1))
            if upper < lower:
                raise ValueError("fixture budget cannot satisfy the declared fixture_bytes lower bound")
        values[name] = _workload_int(_workload_dimension_label(spec, name, lower, upper), lower, upper)
    if values["source_count"] * values["fixture_bytes"] > 16384:
        raise ValueError("total fixture bytes exceed the bounded workload budget")

    mode, fault_point = _WORKLOAD_SCENARIOS[value["scenario"]]
    warm = values.get("cache_warm_state", 0) == 1
    active = values["committed_rows"] * values["active_proportion_pct"] // 100
    derived = {
        "generator": value["generator"], "generator_version": value["generator_version"],
        "scenario": value["scenario"], "reindex_mode": mode, "fault_point": fault_point,
        "vector_dtype": ("float32", "float16")[_workload_int(
            canonical_bytes({"kind": "vector_dtype", "seed": seed}), 0, 1)],
        "generation_id": f"gen-{identity[:16]}", "fixture_digest_algorithm": "sha256",
        "inactive_proportion_pct": 100 - values["active_proportion_pct"],
        "active_rows": active, "inactive_rows": values["committed_rows"] - active,
        "sampling_span_ms": values["sampling_interval_ms"] * values["sample_count"],
        "process_state": ("fresh_process", "reopened_process")[_workload_int(
            canonical_bytes({"kind": "process_state", "seed": seed}), 0, 1)],
        "cache_state": "controlled_warm" if warm else "cold",
        "warm_state_boundary": "preregistration_seal" if warm else None,
        "observation_method": ("monotonic_clock_ns", "process_resource_counters")[_workload_int(
            canonical_bytes({"kind": "observation_method", "seed": seed}), 0, 1)],
        "observation_environment": "local_synthetic_single_process",
        "result_provenance": f"rootc.persistent_index.gen-{identity[:16]}",
    }
    parameters = dict(values)
    parameters.update(derived)
    parameter_doc = {name: parameters[name] for name in sorted(set(_WORKLOAD_DIMENSION_ORDER + _WORKLOAD_DERIVED_FIELDS))
                      if name in parameters}

    sources = []
    source_count = values["source_count"]
    for index in range(source_count):
        order = (index + values["source_order"]) % source_count
        label = canonical_bytes({"kind": "fixture", "identity_digest": identity, "seed": seed,
                                 "index": index, "revision": values["source_revision"],
                                 "order": order, "byte_size": values["fixture_bytes"]})
        source_digest = digest_bytes(label + _workload_bytes(label, values["fixture_bytes"]))
        sources.append({"artifact_id": f"fixture-{index}-{source_digest[:16]}",
                        "path": f"synthetic/{identity[:16]}/fixture-{index}.bin", "sha256": source_digest,
                        "artifact_type": "synthetic_media_fixture", "producer_attempt_id": f"attempt-{identity[:16]}",
                        "revision": values["source_revision"], "order": order,
                        "byte_size": values["fixture_bytes"], "scope": "synthetic_local"})

    dimension = values["vector_dimension"]
    vectors = []
    for row in range(values["committed_rows"]):
        label = canonical_bytes({"kind": "vector", "identity_digest": identity, "seed": seed,
                                 "row": row, "dimension": dimension})
        vectors.append(tuple((byte % 17 - 8) / 8.0 for byte in _workload_bytes(label, dimension)))

    queries = []
    for index in range(values["query_count"]):
        provenance = derived["result_provenance"]
        label = canonical_bytes({"kind": "query", "provenance": provenance, "seed": seed,
                                 "index": index, "dimension": dimension})
        result_count = min(values["top_k"], values["committed_rows"])
        result_ids = tuple(f"row-{(row + index) % values['committed_rows']}-"
                           f"{digest_bytes(label + row.to_bytes(4, 'big'))[:8]}"
                           for row in range(result_count)) if result_count else ()
        queries.append({"query_id": f"query-{index}-{digest_bytes(label)[:8]}",
                        "vector": tuple((byte % 17 - 8) / 8.0 for byte in _workload_bytes(label, dimension)),
                        "top_k": values["top_k"], "ties": min(values["tie_count"], result_count),
                        "result_provenance": provenance, "expected_result_ids": result_ids,
                        "scope": "synthetic_local"})

    observations = {
        "method": derived["observation_method"], "environment": derived["observation_environment"],
        "raw_repetitions": values["observation_repetitions"],
        "observed_resources": ["wall_clock_ns", "peak_rss_bytes"],
        "process_state": derived["process_state"], "cache_state": derived["cache_state"],
        "warm_state_boundary": derived["warm_state_boundary"], "reindex_mode": mode,
        "fault_point": fault_point, "fault_repetitions": values["fault_repetitions"],
    }
    digest_queries = tuple({"query_id": query["query_id"], "vector": query["vector"],
                           "top_k": query["top_k"], "ties": query["ties"],
                           "provenance": query["result_provenance"],
                           "expected_result_ids": query["expected_result_ids"], "scope": "synthetic_local"}
                          for query in queries)
    workload_digest = digest_bytes(canonical_bytes({"spec": spec, "vectors": tuple(vectors),
                                                     "queries": digest_queries}))
    return {
        "schema_version": "1.0", "workload_id": value["workload_id"], "generator": value["generator"],
        "generator_version": value["generator_version"], "seed": seed, "scenario": value["scenario"],
        "scope": "synthetic_local",
        "dimension_bounds": {name: {"minimum": lower, "maximum": upper} for name, lower, upper in triples},
        "parameters": parameter_doc,
        "sampling": {"interval_ms": values["sampling_interval_ms"], "sample_count": values["sample_count"],
                     "span_ms": derived["sampling_span_ms"]},
        "generation": {"generation_id": derived["generation_id"], "vector_dimension": dimension,
                       "vector_dtype": derived["vector_dtype"], "committed_rows": values["committed_rows"],
                       "committed_bytes": values["committed_bytes"],
                       "active_proportion_pct": values["active_proportion_pct"],
                       "inactive_proportion_pct": derived["inactive_proportion_pct"],
                       "active_rows": derived["active_rows"], "inactive_rows": derived["inactive_rows"]},
        "sources": sources, "vectors": vectors, "queries": queries, "observations": observations,
        "identity_digest": identity, "workload_digest": workload_digest,
    }


def _validate_workload(value: Any, preregistration: Any, failures: List[str]) -> None:
    if not isinstance(value, Mapping):
        _refuse(failures, "WORKLOAD_FIELD_INVALID", "not a JSON object")
        return
    if set(value) != set(_WORKLOAD_REQUIRED_FIELDS):
        _refuse(failures, "ADDITIONAL_PROPERTY_FORBIDDEN",
                f"workload.json keys != {sorted(_WORKLOAD_REQUIRED_FIELDS)}")
    if value.get("schema_version") != _PAYLOAD_SCHEMA_VERSIONS["workload.json"]:
        _refuse(failures, "SCHEMA_VERSION_UNTRUSTED",
                f"workload.json schema_version={value.get('schema_version')!r}")
    if isinstance(preregistration, Mapping):
        for workload_field, prereg_field in (("generator", "workload_generator"),
                                              ("generator_version", "workload_version"),
                                              ("seed", "seed"), ("scenario", "scenario")):
            if value.get(workload_field) != preregistration.get(prereg_field):
                _refuse(failures, "IDENTITY_DRIFT",
                        f"workload.{workload_field} disagrees with sealed preregistration")
    try:
        expected = _derive_workload_document(value)
        if canonical_bytes(expected) != canonical_bytes(dict(value)):
            _refuse(failures, "WORKLOAD_FIELD_INVALID",
                    "workload semantics or digests differ from independent deterministic derivation")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        _refuse(failures, "WORKLOAD_FIELD_INVALID", str(exc))


def _validate_decision_document(value: Any, failures: List[str]) -> Optional[Dict[str, Any]]:
    """Strict-closed decision record validation against the verifier's own copy."""
    if not isinstance(value, Mapping):
        _refuse(failures, "DECISION_RECORD_INVALID", "decision.json must be a JSON object")
        return None
    keys = set(value)
    expected = set(_DECISION_DOCUMENT_FIELDS)
    if keys != expected:
        _refuse(failures, "DECISION_RECORD_INVALID",
                f"missing={sorted(expected - keys)} unknown={sorted(keys - expected)}")
        for key in sorted(keys - expected):
            _refuse(failures, "ADDITIONAL_PROPERTY_FORBIDDEN", f"decision.json.{key}")
        for key in sorted(expected - keys):
            _refuse(failures, "DECISION_FIELD_INVALID", f"decision.json missing {key}")
    if value.get("schema_version") != _PAYLOAD_SCHEMA_VERSIONS["decision.json"]:
        _refuse(failures, "SCHEMA_VERSION_UNTRUSTED",
                f"decision.json schema_version={value.get('schema_version')!r}")
    if value.get("record_type") != _DECISION_RECORD_TYPE:
        _refuse(failures, "DECISION_RECORD_INVALID", "decision record type")
    if value.get("rule_version") != _RULE_VERSION:
        _refuse(failures, "DECISION_RECORD_INVALID", "rule_version is not the frozen literal")
    try:
        validity = ProtocolValidity(value["validity"])
    except (TypeError, ValueError):
        _refuse(failures, "DECISION_FIELD_INVALID", f"validity={value.get('validity')!r}")
        validity = None
    try:
        disposition = Disposition(value["disposition"])
    except (TypeError, ValueError):
        _refuse(failures, "DECISION_RECORD_INVALID", f"disposition={value.get('disposition')!r}")
        disposition = None
    eligible = value.get("eligible_candidate_id")
    if eligible is not None and (not isinstance(eligible, str) or not eligible.strip()):
        _refuse(failures, "DECISION_FIELD_INVALID", "eligible_candidate_id")
    if disposition is not None and (eligible is not None) != \
            (disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION):
        _refuse(failures, "DECISION_RECORD_INVALID",
                "eligible_candidate_id exists if and only if the disposition is eligible")
    reasons = value.get("reasons")
    reason_tuple: List[str] = []
    if isinstance(reasons, (str, bytes)) or not isinstance(reasons, (list, tuple)) or not reasons:
        _refuse(failures, "DECISION_FIELD_INVALID", "reasons must be a nonempty sequence")
    else:
        for reason in reasons:
            if not isinstance(reason, str) or _REASON_PATTERN.fullmatch(reason) is None:
                _refuse(failures, "REASON_GRAMMAR_VIOLATION", repr(reason))
                continue
            if reason.split(":", 1)[0] not in _REASON_CODES:
                _refuse(failures, "UNKNOWN_REASON_CODE", reason.split(":", 1)[0])
            reason_tuple.append(reason)
    supporting = value.get("supporting_attempt_ids")
    supporting_tuple: List[str] = []
    if isinstance(supporting, (str, bytes)) or not isinstance(supporting, (list, tuple)):
        _refuse(failures, "DECISION_FIELD_INVALID", "supporting_attempt_ids must be a sequence")
    else:
        for attempt_id in supporting:
            if not isinstance(attempt_id, str) or not attempt_id.strip():
                _refuse(failures, "DECISION_FIELD_INVALID", "supporting attempt identity")
                continue
            supporting_tuple.append(attempt_id)
        if len(set(supporting_tuple)) != len(supporting_tuple):
            _refuse(failures, "DECISION_FIELD_INVALID", "supporting attempt identities must be unique")
    return {
        "closed": keys == expected,
        "validity": validity,
        "disposition": disposition,
        "eligible_candidate_id": eligible if isinstance(eligible, str) else None,
        "reasons": tuple(reason_tuple),
        "supporting_attempt_ids": tuple(supporting_tuple),
    }


def _validate_attempt_rows(rows: Any, expected_attempts: Sequence[str], allowed_exclusions: Sequence[str],
                           run_ids: Sequence[str], sealed_id: Any, fresh: Any,
                           failures: List[str]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    sentinels: List[Dict[str, Any]] = []
    attempts: List[Dict[str, Any]] = []
    for row in rows or ():
        kind = row.get("record_kind")
        if kind == "RUN":
            if set(row) != set(_RUN_SENTINEL_ROW_FIELDS):
                _refuse(failures, "RUN_SENTINEL_VARIANT_CONFLICT", "sentinel key set")
            if row.get("record_id") != _RUN_SENTINEL_RECORD_ID:
                _refuse(failures, "RUN_SENTINEL_VARIANT_CONFLICT", "sentinel record_id")
            if row.get("attempt_id") is not None:
                _refuse(failures, "SENTINEL_ATTEMPT_ID_NOT_NULL", repr(row.get("attempt_id")))
            if row.get("status") != _RUN_SENTINEL_STATUS:
                _refuse(failures, "RUN_SENTINEL_VARIANT_CONFLICT", f"status={row.get('status')!r}")
            reason = row.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                _refuse(failures, "SENTINEL_REASON_REQUIRED", "the sentinel requires a non-blank reason")
            if row.get("run_id") not in run_ids:
                _refuse(failures, "RUN_ID_MISMATCH", f"sentinel run_id={row.get('run_id')!r}")
            sentinels.append(dict(row))
            continue
        if kind != "ATTEMPT":
            _refuse(failures, "UNKNOWN_VARIANT", f"attempts record_kind={kind!r}")
            continue
        usable = True
        if set(row) != set(_ATTEMPT_ROW_FIELDS):
            _refuse(failures, "ATTEMPT_FIELD_INVALID", f"ATTEMPT row keys != {sorted(_ATTEMPT_ROW_FIELDS)}")
            usable = False
        if row.get("record_id") != row.get("attempt_id"):
            _refuse(failures, "RECORD_ID_MISMATCH", "an ATTEMPT record_id equals its attempt id")
            usable = False
        if row.get("attempt_id") == _RUN_SENTINEL_RECORD_ID:
            _refuse(failures, "SENTINEL_ID_COLLISION", "an attempt id may not be the sentinel literal")
            usable = False
        if row.get("attempt_id") not in expected_attempts:
            _refuse(failures, "ATTEMPT_CONSERVATION_VIOLATION",
                    f"{row.get('attempt_id')!r} is not a preregistered attempt id")
            usable = False
        if row.get("run_id") not in run_ids:
            _refuse(failures, "RUN_ID_MISMATCH", f"attempt run_id={row.get('run_id')!r}")
            usable = False
        if row.get("terminal_state") not in _TERMINAL_STATES:
            _refuse(failures, "ATTEMPT_FIELD_INVALID", f"terminal_state={row.get('terminal_state')!r}")
            usable = False
        if row.get("validity") not in _VALIDITY_VALUES:
            _refuse(failures, "ATTEMPT_FIELD_INVALID", f"validity={row.get('validity')!r}")
            usable = False
        if not _opaque("attempt process_id", row.get("process_id"), failures):
            usable = False
        bound = row.get("preregistration_id")
        if bound is not None and bound != sealed_id:
            _refuse(failures, "IDENTITY_DRIFT", "attempt binds a different preregistration")
            usable = False
        exclusion_reason = row.get("exclusion_reason")
        if row.get("terminal_state") == "EXCLUDED":
            if row.get("attempt_id") not in allowed_exclusions:
                _refuse(failures, "EXCLUSION_NOT_PREREGISTERED", "EXCLUDED requires a frozen exclusion")
                usable = False
            if not isinstance(exclusion_reason, str) or not exclusion_reason.strip():
                _refuse(failures, "ATTEMPT_FIELD_INVALID", "an EXCLUDED attempt requires a reason")
                usable = False
        elif exclusion_reason is not None:
            _refuse(failures, "ATTEMPT_FIELD_INVALID", "only preregistered exclusions carry a reason")
            usable = False
        attempts.append({
            "attempt_id": row.get("attempt_id"), "run_id": row.get("run_id"),
            "process_id": row.get("process_id"), "terminal_state": row.get("terminal_state"),
            "validity": row.get("validity"),
            "fresh_required": isinstance(fresh, Mapping) and fresh.get(row.get("attempt_id")) is True,
            "usable": usable,
        })
    return sentinels, attempts


def _validate_observation_rows(rows: Any, attempt_ids: Sequence[str], run_ids: Sequence[str],
                               specs: Mapping[str, Mapping[str, Any]], fixture_digests: Sequence[str],
                               reference_ids: Sequence[str], failures: List[str]) -> List[Dict[str, Any]]:
    cells: List[Dict[str, Any]] = []
    seen_cells = set()
    for row in rows or ():
        if set(row) != set(_OBSERVATION_ROW_FIELDS):
            _refuse(failures, "OBSERVATION_FIELD_INVALID",
                    f"OBSERVATION row keys != {sorted(_OBSERVATION_ROW_FIELDS)}")
            cells.append({"usable": False, "attempt_id": row.get("attempt_id"),
                          "metric_id": row.get("metric_id"), "run_id": row.get("run_id")})
            continue
        if row.get("record_kind") != _OBSERVATION_RECORD_KIND:
            _refuse(failures, "UNKNOWN_VARIANT", f"observation record_kind={row.get('record_kind')!r}")
        usable = True
        attempt_id, run_id, metric_id = row.get("attempt_id"), row.get("run_id"), row.get("metric_id")
        derived_id = _cell_record_id(run_id, attempt_id, metric_id)
        if row.get("record_id") != derived_id:
            _refuse(failures, "CELL_BINDING_MISMATCH",
                    f"record_id {row.get('record_id')!r} != cell identity {derived_id!r}")
            usable = False
        if run_id not in run_ids:
            _refuse(failures, "RUN_ID_MISMATCH", f"observation run_id={run_id!r}")
            usable = False
        if attempt_id not in attempt_ids:
            _refuse(failures, "DANGLING_REFERENCE", f"observation attempt_id={attempt_id!r}")
            usable = False
        spec = specs.get(metric_id)
        if spec is None:
            _refuse(failures, "METRIC_NOT_PREREGISTERED", f"metric_id={metric_id!r}")
            usable = False
        else:
            if row.get("unit") != spec.get("unit"):
                _refuse(failures, "CELL_DERIVATION_MISMATCH", f"unit for {metric_id}")
                usable = False
            if row.get("derivation") != spec.get("derivation"):
                _refuse(failures, "CELL_DERIVATION_MISMATCH", f"derivation for {metric_id}")
                usable = False
        if row.get("source_digest") not in fixture_digests:
            _refuse(failures, "FIXTURE_DIGEST_NOT_PREREGISTERED", f"source_digest for {metric_id}")
            usable = False
        availability = row.get("availability")
        if availability not in _AVAILABILITY_VALUES:
            _refuse(failures, "OBSERVATION_FIELD_INVALID", f"availability={availability!r}")
            usable = False
        value, reason = row.get("value"), row.get("reason")
        if availability == "NOT_OBSERVED":
            if value is not None:
                _refuse(failures, "OBSERVATION_FIELD_INVALID", "NOT_OBSERVED requires a null value")
                usable = False
            if not isinstance(reason, str) or not reason.strip():
                _refuse(failures, "OBSERVATION_FIELD_INVALID", "NOT_OBSERVED requires a reason")
                usable = False
        elif availability == "OBSERVED":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                _refuse(failures, "OBSERVATION_FIELD_INVALID", "OBSERVED requires a numeric value")
                usable = False
            if reason is not None:
                _refuse(failures, "OBSERVATION_FIELD_INVALID", "OBSERVED cannot carry a reason")
                usable = False
        is_assertion = row.get("is_assertion")
        evidence_class = row.get("evidence_class")
        if not isinstance(is_assertion, bool):
            _refuse(failures, "OBSERVATION_FIELD_INVALID", "is_assertion must be boolean")
            usable = False
        elif is_assertion != (evidence_class is not None):
            _refuse(failures, "OBSERVATION_FIELD_INVALID",
                    "an evidence class is required exactly for assertion rows")
            usable = False
        if is_assertion:
            if evidence_class not in _EVIDENCE_CLASSES:
                _refuse(failures, "EVIDENCE_CLASS_INSUFFICIENT", f"evidence_class={evidence_class!r}")
                usable = False
            for field in _ASSERTION_ENVELOPE_FIELDS:
                if not isinstance(row.get(field), str) or not row[field].strip():
                    _refuse(failures, "ASSERTION_ENVELOPE_INCOMPLETE", field)
                    usable = False
            input_refs = row.get("input_refs")
            if not isinstance(input_refs, (list, tuple)) or not input_refs:
                _refuse(failures, "ASSERTION_ENVELOPE_INCOMPLETE", "input_refs")
                usable = False
            elif not set(input_refs) <= set(reference_ids):
                _refuse(failures, "DANGLING_REFERENCE", f"input_refs={sorted(set(input_refs))}")
                usable = False
        elif evidence_class is not None:
            _refuse(failures, "OBSERVATION_FIELD_INVALID", "non-assertion rows cannot claim a class")
            usable = False
        cell = (run_id, attempt_id, metric_id)
        if cell in seen_cells:
            _refuse(failures, "DUPLICATE_ID", f"duplicate metric cell {cell!r}")
            usable = False
        seen_cells.add(cell)
        cells.append({
            "record_id": row.get("record_id"), "attempt_id": attempt_id, "run_id": run_id,
            "metric_id": metric_id, "unit": row.get("unit"), "derivation": row.get("derivation"),
            "source_digest": row.get("source_digest"), "availability": availability,
            "value": value if isinstance(value, (int, float)) and not isinstance(value, bool) else None,
            "is_assertion": bool(is_assertion), "usable": usable,
        })
    return cells


def _validate_fault_rows(rows: Any, attempt_ids: Sequence[str], run_ids: Sequence[str],
                         failures: List[str]) -> List[Dict[str, Any]]:
    assessments: List[Dict[str, Any]] = []
    for row in rows or ():
        kind = row.get("record_kind")
        if kind == "FAULT_EVENT":
            if set(row) != set(_FAULT_EVENT_ROW_FIELDS):
                _refuse(failures, "FAULT_FIELD_INVALID", "FAULT_EVENT row keys")
                continue
            derived_id = _fault_record_id(row.get("run_id"), row.get("attempt_id"), row.get("event_id"))
            if row.get("record_id") != derived_id:
                _refuse(failures, "CELL_BINDING_MISMATCH", "FAULT_EVENT record identity")
            if row.get("run_id") not in run_ids:
                _refuse(failures, "RUN_ID_MISMATCH", f"fault event run_id={row.get('run_id')!r}")
            if row.get("attempt_id") not in attempt_ids:
                _refuse(failures, "DANGLING_REFERENCE", "a fault event must name a retained attempt")
            if not isinstance(row.get("confirmed"), bool):
                _refuse(failures, "FAULT_FIELD_INVALID", "fault event confirmed must be boolean")
            continue
        if kind != "RECOVERY_ASSESSMENT":
            _refuse(failures, "UNKNOWN_VARIANT", f"fault/recovery record_kind={kind!r}")
            continue
        usable = True
        if set(row) != set(_RECOVERY_ROW_FIELDS):
            _refuse(failures, "FAULT_FIELD_INVALID", "RECOVERY_ASSESSMENT row keys")
            usable = False
        derived_id = _recovery_record_id(row.get("run_id"), row.get("attempt_id"),
                                         row.get("assessment_id"))
        if row.get("record_id") != derived_id:
            _refuse(failures, "CELL_BINDING_MISMATCH", "RECOVERY_ASSESSMENT record identity")
            usable = False
        if row.get("run_id") not in run_ids:
            _refuse(failures, "RUN_ID_MISMATCH", f"recovery run_id={row.get('run_id')!r}")
            usable = False
        if row.get("attempt_id") not in attempt_ids:
            _refuse(failures, "DANGLING_REFERENCE", "a recovery record must name a retained attempt")
            usable = False
        predicates = row.get("predicate_results")
        if not isinstance(predicates, (list, tuple)) or any(
                not isinstance(item, Mapping) or set(item) != {"name", "result"}
                or not isinstance(item.get("name"), str) or not item["name"].strip()
                or not isinstance(item.get("result"), bool) for item in predicates):
            _refuse(failures, "FAULT_FIELD_INVALID", "predicate_results must be closed name/result pairs")
            usable = False
        for field in ("invariant_preserved", "injection_confirmed", "harness_failed"):
            if not isinstance(row.get(field), bool):
                _refuse(failures, "FAULT_FIELD_INVALID", f"{field} must be boolean")
                usable = False
        if row.get("availability") not in _AVAILABILITY_VALUES:
            _refuse(failures, "FAULT_FIELD_INVALID", f"availability={row.get('availability')!r}")
            usable = False
        observed = row.get("observed_fault_point")
        if observed is not None and (not isinstance(observed, str) or not observed.strip()):
            _refuse(failures, "FAULT_FIELD_INVALID", "observed_fault_point must be nonblank or null")
            usable = False
        assessments.append({
            "attempt_id": row.get("attempt_id"), "run_id": row.get("run_id"),
            "injection_confirmed": row.get("injection_confirmed") is True,
            "harness_failed": row.get("harness_failed") is True,
            "observed_fault_point": observed if isinstance(observed, str) else None,
            "predicate_results": tuple((item["name"], item["result"]) for item in predicates)
            if isinstance(predicates, (list, tuple)) else (),
            "usable": usable,
        })
    return assessments


# --------------------------------------------------------------------------- #
# Verifier-side identity derivations (pure functions of allowed primitives)
# --------------------------------------------------------------------------- #
def _cell_record_id(run_id: Any, attempt_id: Any, metric_id: Any) -> str:
    return _derived_id("observation", [run_id, attempt_id, metric_id])


def _fault_record_id(run_id: Any, attempt_id: Any, event_id: Any) -> str:
    return _derived_id("fault", [run_id, attempt_id, event_id])


def _recovery_record_id(run_id: Any, attempt_id: Any, assessment_id: Any) -> str:
    return _derived_id("recovery", [run_id, attempt_id, assessment_id])


def _derived_id(kind: str, seed: Any) -> str:
    """Recompute an opaque record identity with the allowed primitives (no producer call)."""
    try:
        material = canonical_bytes(seed)
    except (TypeError, ValueError):
        return ""
    return f"{kind}_{digest_bytes(material)[:32]}"


def _normalize_denominator(value: Any) -> str:
    return " ".join(str(value).replace("-", " ").replace("_", " ").lower().split())


_DENOMINATOR_SELECTORS: Mapping[str, Any] = {
    "all attempts": lambda state, validity: True,
    "attempted attempts": lambda state, validity: state in ("COMPLETED", "FAILED"),
    "completed attempts": lambda state, validity: state == "COMPLETED",
    "valid attempts": lambda state, validity: validity == "VALID",
}


def _crossed(value: float, operator: str, bound: float) -> bool:
    if operator == "lt":
        return not (value < bound)
    if operator == "lte":
        return not (value <= bound)
    if operator == "gt":
        return not (value > bound)
    if operator == "gte":
        return not (value >= bound)
    return not (value == bound)


# --------------------------------------------------------------------------- #
# Verifier-side reducer (the same precedence, recomputed independently)
# --------------------------------------------------------------------------- #
def _recompute_disposition(payload: Any, attempts: List[Dict[str, Any]], cells: List[Dict[str, Any]],
                           assessments: List[Dict[str, Any]], expected_attempts: Sequence[str],
                           seal_intact: bool, failures: List[str]
                           ) -> Tuple[Optional[Disposition], Optional[str], List[str]]:
    """Return (disposition, eligible_candidate_id, unreachable-level markers)."""
    if not isinstance(payload, Mapping) or set(payload) != set(_PREREGISTRATION_REQUIRED_FIELDS):
        return Disposition.PRECONDITION_UNMET, None, []
    if payload.get("scope") != _MANIFEST_SCOPE or not _policy_allowed(payload):
        return Disposition.PRECONDITION_UNMET, None, []

    metrics = [metric for metric in payload.get("metrics") or [] if isinstance(metric, Mapping)]
    specs = {metric.get("metric_id"): metric for metric in metrics}
    fixtures = list((payload.get("fixture_digests") or {}).values())
    run_ids = list(payload.get("expected_run_ids") or [])
    allowed_exclusions = list(payload.get("allowed_exclusions") or [])
    fresh = payload.get("fresh_process_requirements")
    fresh = fresh if isinstance(fresh, Mapping) else {}
    threshold = payload.get("threshold") if isinstance(payload.get("threshold"), Mapping) else {}
    fault_point = payload.get("fault_point")
    confirmation = payload.get("fault_injection_confirmation")
    confirmation_required = isinstance(confirmation, Mapping) and confirmation.get("required") is True

    # ---- level 2 ---------------------------------------------------------- #
    if not seal_intact:
        return Disposition.INVALID_PROTOCOL, None, []
    valid_attempts = [row for row in attempts if row["usable"]]
    for row in attempts:
        if row["usable"] and row["terminal_state"] == "COMPLETED" and row["validity"] == "VALID" \
                and row["fresh_required"] and sum(
                    1 for other in attempts if other["usable"]
                    and other["process_id"] == row["process_id"]) > 1:
            row["fresh_identity_violated"] = True
    for row in attempts:
        if row["usable"] and row["validity"] == "VALID" and row.get("fresh_identity_violated"):
            row["effective_validity"] = "INVALID"
        else:
            row["effective_validity"] = row["validity"]

    derived_validity: Dict[str, str] = {}
    for row in attempts:
        if row["terminal_state"] == "COMPLETED":
            structurally_covered = True
            for metric_id, spec in specs.items():
                if not spec.get("required"):
                    continue
                if row["attempt_id"] not in _denominator_ids(spec, valid_attempts):
                    continue
                cell = next((item for item in cells if item.get("attempt_id") == row["attempt_id"]
                             and item.get("metric_id") == metric_id), None)
                if cell is None:
                    _refuse(failures, "REQUIRED_CELL_MISSING", f"{metric_id}:{row['attempt_id']}")
                    structurally_covered = False
                elif not cell.get("usable"):
                    structurally_covered = False
            if row.get("fresh_identity_violated"):
                structurally_covered = False
            derived_validity[row["attempt_id"]] = "VALID" if structurally_covered else "INVALID"
        else:
            derived_validity[row["attempt_id"]] = row["validity"]
    for row in attempts:
        if row["usable"] and derived_validity.get(row["attempt_id"]) != row["validity"]:
            _refuse(failures, "CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",
                    f"{row['attempt_id']} claims {row['validity']} "
                    f"but the raw evidence supports {derived_validity.get(row['attempt_id'])}")
        row["effective_validity"] = derived_validity.get(row["attempt_id"], row["validity"])

    for item in assessments:
        if item["observed_fault_point"] is not None and item["observed_fault_point"] != fault_point:
            _refuse(failures, "INVALID_WRONG_FAULT_POINT",
                    f"observed {item['observed_fault_point']!r} != declared {fault_point!r}")
            return Disposition.INVALID_PROTOCOL, None, []
    for item in assessments:
        if item["harness_failed"]:
            _refuse(failures, "INVALID_HARNESS_MALFUNCTION", "the harness could not prove the point")
            return Disposition.INVALID_PROTOCOL, None, []
    protocol_valid = bool(attempts) and all(
        row["usable"] and row["effective_validity"] == "VALID" for row in attempts) and bool(valid_attempts)
    if not protocol_valid:
        return Disposition.INVALID_PROTOCOL, None, []

    cells_by_metric: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for metric_id in specs:
        cells_by_metric[metric_id] = {
            item["attempt_id"]: item for item in cells
            if item.get("metric_id") == metric_id and item.get("attempt_id")
        }

    # ---- level 3 ---------------------------------------------------------- #
    denominator_conserved = True
    for metric_id, spec in specs.items():
        denominator = set(_denominator_ids(spec, valid_attempts))
        for cell in cells_by_metric[metric_id].values():
            if cell["attempt_id"] not in denominator:
                _refuse(failures, "CELL_OUTSIDE_DENOMINATOR", f"{metric_id}:{cell['attempt_id']}")
                denominator_conserved = False
    required_complete = True
    for metric_id, spec in specs.items():
        if not spec.get("required"):
            continue
        denominator_valid = {row["attempt_id"] for row in valid_attempts
                             if row["effective_validity"] == "VALID"
                             and row["attempt_id"] in set(_denominator_ids(spec, valid_attempts))}
        if not denominator_valid:
            required_complete = False
            continue
        for attempt_id in sorted(denominator_valid):
            cell = cells_by_metric[metric_id].get(attempt_id)
            if cell is None:
                _refuse(failures, "REQUIRED_CELL_MISSING", f"{metric_id}:{attempt_id}")
                required_complete = False
            elif not cell.get("usable"):
                required_complete = False
            elif cell.get("availability") != "OBSERVED":
                # An honest, reasoned NOT_OBSERVED row is an availability status,
                # never a satisfaction claim and never a validity defect: it makes
                # required-observation coverage incomplete, which lands at the
                # DISPOSITION level as INSUFFICIENT_EVIDENCE (the producer's
                # reading).  It deliberately records no failure, because a
                # failure would mark a legitimately published bundle invalid.
                required_complete = False

    failure_accounting = bool(attempts) and len({row["attempt_id"] for row in attempts}) == len(attempts) \
        and {row["attempt_id"] for row in attempts if row["usable"]} == set(expected_attempts)

    threshold_values: Dict[str, float] = {}
    threshold_metric = threshold.get("metric_id")
    if threshold_metric in cells_by_metric:
        for attempt_id, cell in cells_by_metric[threshold_metric].items():
            if cell.get("usable") and cell.get("availability") == "OBSERVED" and cell.get("value") is not None:
                threshold_values[attempt_id] = float(cell["value"])

    if not required_complete:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"]
    absent_recovery = False
    if confirmation_required:
        needed = {row["attempt_id"] for row in valid_attempts
                  if row["effective_validity"] == "VALID" and row["terminal_state"] == "COMPLETED"}
        confirmed = {item["attempt_id"] for item in assessments
                     if item["usable"] and item["injection_confirmed"] and not item["harness_failed"]
                     and item["observed_fault_point"] == fault_point}
        absent_recovery = not needed <= confirmed
        if absent_recovery:
            _refuse(failures, "RECOVERY_NOT_OBSERVED", "a required fault injection is not confirmed")
            return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"]
    if not denominator_conserved:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_DENOMINATOR"]
    if not failure_accounting:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_FAILURE_ACCOUNTING"]

    completed_valid = [row for row in valid_attempts if row["effective_validity"] == "VALID"
                       and row["terminal_state"] == "COMPLETED"]
    if len(completed_valid) < _MIN_INDEPENDENT_ATTEMPTS:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_REPETITIONS"]
    observed_completed = [row for row in completed_valid if row["attempt_id"] in threshold_values]
    if len(observed_completed) < _MIN_INDEPENDENT_ATTEMPTS:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_REPETITIONS"]
    fresh_observed = [row for row in observed_completed if fresh.get(row["attempt_id"]) is True]
    if len(fresh_observed) < _MIN_INDEPENDENT_ATTEMPTS:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_INDEPENDENCE"]

    by_process: Dict[str, Dict[str, Any]] = {}
    for row in sorted(observed_completed, key=lambda item: item["attempt_id"]):
        if fresh.get(row["attempt_id"]) is True:
            by_process.setdefault(row["process_id"], row)
    supporting = tuple(sorted(by_process.values(), key=lambda item: item["attempt_id"]))
    if len({row["process_id"] for row in fresh_observed}) < _MIN_INDEPENDENT_ATTEMPTS \
            or len(supporting) < _MIN_INDEPENDENT_ATTEMPTS:
        return Disposition.INSUFFICIENT_EVIDENCE, None, ["INSUFFICIENT_INDEPENDENCE"]

    # ---- level 4 ---------------------------------------------------------- #
    operator, bound = threshold.get("operator"), threshold.get("value")
    if operator not in _THRESHOLD_OPERATORS or isinstance(bound, bool) \
            or not isinstance(bound, (int, float)):
        return Disposition.INVALID_PROTOCOL, None, []
    directions = {_DIRECTION_BY_OPERATOR[operator]}
    outcomes = tuple(
        _crossed(threshold_values[row["attempt_id"]], operator, float(bound)) for row in supporting)
    if not any(outcomes):
        return Disposition.NO_DEFICIT_OBSERVED, None, []
    if not all(outcomes) or len(directions) != 1:
        return Disposition.CLASSIFICATION_AMBIGUOUS, None, []

    # ---- level 5 ---------------------------------------------------------- #
    declared = [item for item in payload.get("candidate_mechanisms") or [] if isinstance(item, Mapping)]
    if not declared:
        return Disposition.NO_MECHANISM_MAPPED, None, []
    supporting_ids = {row["attempt_id"] for row in supporting}
    supporting_assessments = [item for item in assessments
                              if item["usable"] and item["attempt_id"] in supporting_ids]
    if not supporting_assessments or not any(item["predicate_results"] for item in supporting_assessments):
        return Disposition.DEFICIT_REPRODUCED, None, []
    causes: List[str] = []
    for mechanism in declared:
        if mechanism.get("cause_id") not in causes:
            causes.append(mechanism.get("cause_id"))
    survivors = [
        cause for cause in causes
        if all(any(name == cause and outcome for name, outcome in item["predicate_results"])
               for item in supporting_assessments)
    ]
    if len(survivors) != 1:
        return Disposition.CLASSIFICATION_AMBIGUOUS, None, []
    cause = survivors[0]
    mapped = [mechanism.get("mechanism_id") for mechanism in declared
              if mechanism.get("cause_id") == cause
              and mechanism.get("addresses_metric_id") == threshold_metric]
    if not mapped:
        return Disposition.NO_MECHANISM_MAPPED, None, []
    if len(mapped) > 1:
        return Disposition.CLASSIFICATION_AMBIGUOUS, None, []
    return Disposition.ELIGIBLE_FOR_LATER_EVALUATION, mapped[0], []


def _denominator_ids(spec: Mapping[str, Any], attempts: Sequence[Dict[str, Any]]) -> Tuple[str, ...]:
    selector = _DENOMINATOR_SELECTORS.get(_normalize_denominator(spec.get("denominator")))
    if selector is None:
        return ()
    exclusions = {item for item in spec.get("exclusions") or [] if isinstance(item, str)}
    return tuple(
        row["attempt_id"] for row in attempts
        if row["terminal_state"] != "EXCLUDED" and row["attempt_id"] not in exclusions
        and selector(row["terminal_state"], row.get("effective_validity", row["validity"]))
    )


# --------------------------------------------------------------------------- #
# The verifier
# --------------------------------------------------------------------------- #
def verify_bundle(bundle_root: Path) -> VerificationReport:
    """Recompute every reported property of one serialized bundle directory.

    Fail-closed at every step; every verification is performed against bytes re-read
    from disk at call time and nothing is cached.  The report is returned to the
    caller and is never written into the bundle.
    """
    failures: List[str] = []
    root = Path(bundle_root)
    if root.is_symlink():
        _refuse(failures, "BUNDLE_ROOT_SYMLINK", str(root))
        return _report(failures)
    if not root.is_dir():
        _refuse(failures, "BUNDLE_ROOT_NOT_DIRECTORY", str(root))
        return _report(failures)
    listed = sorted(item.name for item in root.iterdir())
    expected = set(_CANONICAL_BUNDLE_MEMBERS)
    for name in sorted(expected - set(listed)):
        _refuse(failures, "MISSING_ARTIFACT", name)
    for name in sorted(set(listed) - expected):
        _refuse(failures, "UNEXPECTED_ARTIFACT", name)
    raws: Dict[str, bytes] = {}
    for name in _CANONICAL_BUNDLE_MEMBERS:
        if name in listed:
            raw = _read_member(root, name, failures)
            if raw is not None:
                raws[name] = raw
    members_complete = set(raws) == expected

    try:
        verified_bundle_digest(root)
    except VerificationRefusal as refusal:
        _refuse(failures, refusal.code, refusal.detail)

    # ---- manifest --------------------------------------------------------- #
    manifest = _decode_object(_MANIFEST_MEMBER, raws[_MANIFEST_MEMBER], failures)
    declared: Dict[str, Mapping[str, Any]] = {}
    if isinstance(manifest, Mapping):
        _scan_scope_closed(manifest, "manifest", failures)
        _refuse_artifact_supplied_schemas(manifest, "manifest", failures)
        for key in sorted(set(manifest) & _MANIFEST_FORBIDDEN_KEYS):
            _refuse(failures, "ADDITIONAL_PROPERTY_FORBIDDEN", f"manifest.{key}")
        # Eleven-key closure: SET equality here, ORDER equality by the canonical byte
        # check in _decode_object (sort_keys) plus the artifacts prefixItems order below.
        if set(manifest) != set(_MANIFEST_KEYS):
            _refuse(failures, "MANIFEST_FIELD_MISMATCH",
                    f"missing={sorted(set(_MANIFEST_KEYS) - set(manifest))} "
                    f"unknown={sorted(set(manifest) - set(_MANIFEST_KEYS))}")
        if manifest.get("schema_version") != _MANIFEST_SCHEMA_VERSION \
                or manifest.get("record_type") != _MANIFEST_RECORD_TYPE:
            _refuse(failures, "SCHEMA_VERSION_UNTRUSTED", "manifest schema version or record type")
        if manifest.get("scope") != _MANIFEST_SCOPE:
            _refuse(failures, "SCOPE_NOT_SYNTHETIC_LOCAL", f"manifest.scope={manifest.get('scope')!r}")
        producer = manifest.get("producer")
        if not isinstance(producer, Mapping) or set(producer) != set(_PRODUCER_FIELDS):
            _refuse(failures, "MANIFEST_FIELD_MISMATCH", "manifest.producer must be closed")
        else:
            if producer.get("producer_kind") != _PRODUCER_KIND:
                _refuse(failures, "MANIFEST_FIELD_MISMATCH", "producer_kind")
            _opaque("producer_id", producer.get("producer_id"), failures)
            if not isinstance(producer.get("producer_version"), str) \
                    or not producer["producer_version"].strip():
                _refuse(failures, "MANIFEST_FIELD_MISMATCH", "producer_version")
            for field in ("execution_commit", "root_c_commit"):
                value = producer.get(field)
                if not isinstance(value, str) or _GIT_SHA_PATTERN.fullmatch(value) is None:
                    _refuse(failures, "MANIFEST_FIELD_MISMATCH", f"producer.{field}")
        for field in ("bundle_id", "run_id", "preregistration_id"):
            _opaque(f"manifest.{field}", manifest.get(field), failures)
        if not isinstance(manifest.get("protocol_version"), str) \
                or not manifest["protocol_version"].strip():
            _refuse(failures, "MANIFEST_FIELD_MISMATCH", "protocol_version")

        policy_refs = manifest.get("policy_refs")
        if isinstance(policy_refs, (str, bytes)) or not isinstance(policy_refs, (list, tuple)) \
                or len(policy_refs) != len(_GOVERNED_PAYLOAD_ARTIFACT_TYPES) \
                or tuple(item.get("artifact_type") if isinstance(item, Mapping) else None
                         for item in policy_refs) != _GOVERNED_PAYLOAD_ARTIFACT_TYPES:
            _refuse(failures, "POLICY_REF_MISSING",
                    "policy_refs must name every governed payload artifact type in order")
        else:
            for item in policy_refs:
                if not isinstance(item, Mapping) or set(item) != set(_POLICY_REF_FIELDS):
                    _refuse(failures, "MANIFEST_FIELD_MISMATCH", "policy_ref must be closed")
                    continue
                if item.get("decision") != _POLICY_DECISION_ALLOW:
                    _refuse(failures, "POLICY_DECISION_NOT_ALLOW", str(item.get("artifact_type")))
                _opaque("policy_decision_id", item.get("policy_decision_id"), failures)
                _digest("policy_digest", item.get("policy_digest"), failures)

        input_refs = manifest.get("input_refs")
        reference_ids: List[str] = []
        if isinstance(input_refs, (str, bytes)) or not isinstance(input_refs, (list, tuple)) \
                or not input_refs:
            _refuse(failures, "MANIFEST_FIELD_MISMATCH", "input_refs must be a nonempty sequence")
        else:
            for item in input_refs:
                if not isinstance(item, Mapping) or set(item) != set(_INPUT_REF_FIELDS):
                    _refuse(failures, "MANIFEST_FIELD_MISMATCH", "input_ref must be closed")
                    continue
                if not _opaque("input_ref ref_id", item.get("ref_id"), failures):
                    continue
                reference_ids.append(item["ref_id"])
                _path_form(item.get("path"), failures)
                _digest("input_ref digest", item.get("digest"), failures)
            if len(set(reference_ids)) != len(reference_ids):
                _refuse(failures, "DUPLICATE_REF", "input_ref ref_id values must be unique")
            paths = [item.get("path") for item in input_refs if isinstance(item, Mapping)]
            if len(set(map(str, paths))) != len(paths):
                _refuse(failures, "DUPLICATE_REF", "input_ref paths must be unique")
            if _PREREGISTRATION_INPUT_REF_ID not in reference_ids \
                    or _CODE_IDENTITY_INPUT_REF_ID not in reference_ids:
                _refuse(failures, "PREREGISTRATION_REF_MISSING",
                        "input_refs must declare the sealed preregistration and the code identity")

        artifacts = manifest.get("artifacts")
        if isinstance(artifacts, (str, bytes)) or not isinstance(artifacts, (list, tuple)):
            _refuse(failures, "MANIFEST_FIELD_MISMATCH", "artifacts must be a sequence")
        else:
            declared_paths: List[Any] = []
            for index, item in enumerate(artifacts):
                if not isinstance(item, Mapping) or set(item) != set(_ARTIFACT_ENTRY_FIELDS):
                    _refuse(failures, "MANIFEST_FIELD_MISMATCH", f"artifact {index} must be closed")
                    continue
                path = item.get("path")
                if _path_form(path, failures) and path not in _PATH_DISPATCH:
                    _refuse(failures, "UNEXPECTED_PATH", repr(path))
                    continue
                declared_paths.append(path)
                binding = _PATH_DISPATCH.get(path)
                if binding is None:
                    continue
                expected_path = _PAYLOAD_MEMBERS[index] if index < len(_PAYLOAD_MEMBERS) else None
                if path != expected_path:
                    _refuse(failures, "ARTIFACT_ORDER_MISMATCH",
                            f"artifact {index} must be {expected_path!r}, got {path!r}")
                if item.get("artifact_type") != binding.artifact_type:
                    _refuse(failures, "ARTIFACT_TYPE_MISMATCH", str(path))
                if item.get("media_type") != binding.media_type:
                    _refuse(failures, "MEDIA_TYPE_MISMATCH", str(path))
                version = item.get("schema_version")
                if version != binding.schema_version:
                    code = "SCHEMA_VERSION_DISAGREEMENT" if version in {
                        member.schema_version for member in _PATH_DISPATCH.values()
                    } else "SCHEMA_VERSION_UNTRUSTED"
                    _refuse(failures, code, f"{path} schema_version={version!r}")
                _digest("artifact digest", item.get("digest"), failures)
                _nonneg_int("byte_count", item.get("byte_count"), failures)
                _nonneg_int("record_count", item.get("record_count"), failures)
                declared[path] = item
            if len(declared_paths) != len(_PAYLOAD_MEMBERS):
                _refuse(failures, "ARTIFACT_ORDER_MISMATCH",
                        "the manifest must list exactly the six payloads in canonical order")
            if len(set(declared_paths)) != len(declared_paths):
                _refuse(failures, "DUPLICATE_REF", "manifest artifact paths must be unique")
            for name in _PAYLOAD_MEMBERS:
                if name in raws and name not in declared:
                    _refuse(failures, "UNREFERENCED_ARTIFACT", name)

    if not members_complete:
        # A missing or unreadable member is already refused above; the manifest-level
        # refusals have been emitted too, but payload semantics are unavailable.
        return _report(failures)

    # ---- payload parse and dispatch --------------------------------------- #
    preregistration = _decode_object("preregistration.json", raws["preregistration.json"], failures)
    parsed: Dict[str, Any] = {"preregistration.json": preregistration}
    for name in _PAYLOAD_MEMBERS[1:]:
        binding = _PATH_DISPATCH[name]
        if binding.wire_type == "jsonl":
            parsed[name] = _decode_rows(name, raws[name], failures)
        else:
            parsed[name] = _decode_object(name, raws[name], failures)
        if raws[name] == b"" and name == "attempts.jsonl":
            _refuse(failures, "ATTEMPTS_FILE_EMPTY", "attempts.jsonl may never be empty")
    for name in _PAYLOAD_MEMBERS:
        entry = declared.get(name)
        if entry is None:
            continue
        raw = raws[name]
        if entry.get("digest") != digest_bytes(raw):
            _refuse(failures, "DIGEST_MISMATCH", name)
        if entry.get("byte_count") != len(raw):
            _refuse(failures, "BYTE_COUNT_MISMATCH", name)
        if _PATH_DISPATCH[name].wire_type == "jsonl":
            count = len(parsed[name]) if isinstance(parsed[name], list) else 0
        else:
            count = 1
        if entry.get("record_count") != count:
            _refuse(failures, "RECORD_COUNT_MISMATCH", name)

    empty_permitted = _blocked_state_permitted(preregistration)
    attempt_rows = parsed.get("attempts.jsonl") or []
    observation_rows = parsed.get("observations.jsonl") or []
    fault_rows_raw = parsed.get("fault_recovery.jsonl") or []
    decision_value = parsed.get("decision.json")
    claimed_disposition_text = decision_value.get("disposition") \
        if isinstance(decision_value, Mapping) else None
    started = any(row.get("record_kind") == "ATTEMPT" for row in attempt_rows) \
        or bool(observation_rows) or bool(fault_rows_raw) \
        or (claimed_disposition_text is not None
            and claimed_disposition_text not in _NON_OUTCOME_DISPOSITIONS)
    # Per-class reading of the binding paragraph: the file itself evidences that no
    # record of its class began (it holds none), and the frozen protocol must permit
    # the blocked state.  Missing REQUIRED observations are refused by the accounting
    # layer below, which is the load-bearing check.
    for name in ("observations.jsonl", "fault_recovery.jsonl"):
        if raws[name] == b"" and not empty_permitted:
            _refuse(failures, "EMPTY_ARTIFACT_NOT_PERMITTED",
                    f"{name} may be empty only when the frozen protocol permits that state")

    _validate_preregistration(preregistration, failures)
    _validate_workload(parsed.get("workload.json"), preregistration, failures)
    for name in _PAYLOAD_MEMBERS:
        _scan_scope_closed(parsed[name], name, failures)
        _refuse_artifact_supplied_schemas(parsed[name], name, failures)
    decision = _validate_decision_document(decision_value, failures)

    payload_prereg = preregistration if isinstance(preregistration, Mapping) else {}
    expected_attempts = [item for item in payload_prereg.get("expected_attempt_ids") or []
                         if isinstance(item, str)]
    run_ids = [item for item in payload_prereg.get("expected_run_ids") or [] if isinstance(item, str)]
    allowed_exclusions = [item for item in payload_prereg.get("allowed_exclusions") or []
                          if isinstance(item, str)]
    fresh = payload_prereg.get("fresh_process_requirements")
    specs = {metric.get("metric_id"): metric
             for metric in payload_prereg.get("metrics") or [] if isinstance(metric, Mapping)}
    fixtures = [value for value in (payload_prereg.get("fixture_digests") or {}).values()]
    reference_ids = []
    if isinstance(manifest, Mapping) and isinstance(manifest.get("input_refs"), (list, tuple)):
        reference_ids = [item.get("ref_id") for item in manifest["input_refs"]
                         if isinstance(item, Mapping)]
    sentinels, attempts = _validate_attempt_rows(
        attempt_rows, expected_attempts, allowed_exclusions, run_ids,
        payload_prereg.get("preregistration_id"), fresh, failures)
    if len(sentinels) > 1:
        _refuse(failures, "SENTINEL_COUNT", "at most one run-level sentinel row is permitted")
    if sentinels and started:
        _refuse(failures, "RUN_SENTINEL_WITH_STARTED_ATTEMPTS",
                "a run-level sentinel cannot accompany started evidence")
    if _RUN_SENTINEL_RECORD_ID in expected_attempts:
        _refuse(failures, "SENTINEL_ID_COLLISION", "no preregistered attempt id may be the literal")
    attempt_ids = [row["attempt_id"] for row in attempts]
    if len(set(attempt_ids)) != len(attempt_ids):
        _refuse(failures, "DUPLICATE_ID", "attempt ids must be unique")
    if attempts and set(attempt_ids) != set(expected_attempts):
        _refuse(failures, "ATTEMPT_CONSERVATION_VIOLATION",
                "attempt rows must cover the preregistered attempt set exactly")
    if not sentinels and not attempts and attempt_rows:
        _refuse(failures, "SENTINEL_MISSING", "attempts.jsonl must never be empty")
    cells = _validate_observation_rows(observation_rows, attempt_ids, run_ids, specs, fixtures,
                                       reference_ids, failures)
    assessments = _validate_fault_rows(fault_rows_raw, attempt_ids, run_ids, failures)

    # ---- identity, policy and seal recomputation -------------------------- #
    manifest_run_id = manifest.get("run_id") if isinstance(manifest, Mapping) else None
    if manifest_run_id is not None and manifest_run_id not in run_ids:
        _refuse(failures, "RUN_ID_MISMATCH", f"manifest.run_id={manifest_run_id!r}")
    if isinstance(manifest, Mapping):
        if manifest.get("preregistration_id") != payload_prereg.get("preregistration_id") \
                or manifest.get("protocol_version") != payload_prereg.get("protocol_version"):
            _refuse(failures, "IDENTITY_DRIFT", "manifest identity disagrees with the preregistration")
        producer = manifest.get("producer") if isinstance(manifest.get("producer"), Mapping) else {}
        if producer.get("execution_commit") != payload_prereg.get("execution_commit") \
                or producer.get("root_c_commit") != payload_prereg.get("root_c_commit"):
            _refuse(failures, "IDENTITY_DRIFT", "producer commits disagree with the preregistration")
    for row in attempts:
        if manifest_run_id is not None and row["usable"] and row["run_id"] != manifest_run_id:
            _refuse(failures, "RUN_ID_MISMATCH",
                    f"attempt {row['attempt_id']} run_id != manifest run_id")
    for cell in cells:
        if manifest_run_id is not None and cell.get("usable") and cell.get("run_id") != manifest_run_id:
            _refuse(failures, "RUN_ID_MISMATCH", f"observation run_id != manifest run_id")
    for item in assessments:
        if manifest_run_id is not None and item.get("usable") and item.get("run_id") != manifest_run_id:
            _refuse(failures, "RUN_ID_MISMATCH", "recovery run_id != manifest run_id")
    policy_refs = payload_prereg.get("artifact_policy_refs")
    if isinstance(manifest, Mapping) and isinstance(policy_refs, Mapping):
        for item in manifest.get("policy_refs") or []:
            if not isinstance(item, Mapping):
                continue
            artifact_type = item.get("artifact_type")
            entry = policy_refs.get(artifact_type) if isinstance(policy_refs, Mapping) else None
            if not isinstance(entry, Mapping):
                _refuse(failures, "POLICY_REF_MISSING", str(artifact_type))
                continue
            if item.get("policy_decision_id") != entry.get("decision_id"):
                _refuse(failures, "POLICY_DECISION_NOT_ALLOW", f"{artifact_type} decision id")
            if item.get("policy_digest") != digest_bytes(canonical_bytes(entry)):
                _refuse(failures, "DIGEST_MISMATCH", f"{artifact_type} policy digest")
    seal_intact = True
    if isinstance(manifest, Mapping) and isinstance(manifest.get("input_refs"), (list, tuple)):
        seal_digest = digest_bytes(raws["preregistration.json"])
        by_ref = {item.get("ref_id"): item for item in manifest["input_refs"]
                  if isinstance(item, Mapping)}
        prereg_ref = by_ref.get(_PREREGISTRATION_INPUT_REF_ID)
        if not isinstance(prereg_ref, Mapping) or prereg_ref.get("digest") != seal_digest:
            _refuse(failures, "PREREGISTRATION_NOT_SEALED", "preregistration input ref digest")
            seal_intact = False
        code_ref = by_ref.get(_CODE_IDENTITY_INPUT_REF_ID)
        if not isinstance(code_ref, Mapping) \
                or code_ref.get("digest") != payload_prereg.get("execution_digest"):
            _refuse(failures, "PREREGISTRATION_NOT_SEALED", "code identity input ref digest")
            seal_intact = False
        member_digests = {entry.get("path"): entry.get("digest") for entry in
                          (manifest.get("artifacts") or []) if isinstance(entry, Mapping)}
        for item in manifest["input_refs"]:
            if not isinstance(item, Mapping):
                continue
            if item.get("path") in member_digests and item.get("digest") != member_digests[item["path"]]:
                _refuse(failures, "REFERENCE_DIGEST_MISMATCH", str(item.get("ref_id")))

    supporting = decision.get("supporting_attempt_ids") if decision else ()
    for attempt_id in supporting or ():
        if attempt_id not in attempt_ids:
            _refuse(failures, "DANGLING_REFERENCE",
                    f"decision supporting attempt id {attempt_id!r} is not in the bundle")

    # ---- recomputed disposition and claim comparison ---------------------- #
    disposition: Optional[Disposition] = None
    eligible: Optional[str] = None
    protocol = ProtocolValidity.INVALID
    try:
        legal_blocked = bool(sentinels) and not attempts and not started
        if legal_blocked:
            disposition, eligible = Disposition.INSUFFICIENT_EVIDENCE, None
            protocol = ProtocolValidity.VALID
        else:
            disposition, eligible, _markers = _recompute_disposition(
                payload_prereg, attempts, cells, assessments, expected_attempts, seal_intact, failures)
            if disposition is not None:
                protocol = ProtocolValidity.INVALID if disposition.value in _INVALID_VALIDITY_DISPOSITIONS \
                    else ProtocolValidity.VALID
        if decision is not None and disposition is not None \
                and decision.get("disposition") is not None:
            if decision["validity"] is not None and decision["validity"] is not protocol:
                _refuse(failures, "CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",
                        f"decision claims {decision['validity'].value} "
                        f"but the recomputation is {protocol.value}")
            if decision["disposition"] is not disposition:
                _refuse(failures, "RECOMPUTED_DISPOSITION_MISMATCH",
                        f"decision claims {decision['disposition'].value} "
                        f"but the recomputation is {disposition.value}")
            if decision["eligible_candidate_id"] != eligible:
                _refuse(failures, "ELIGIBLE_CANDIDATE_MISMATCH",
                        f"decision claims {decision['eligible_candidate_id']!r} "
                        f"but the recomputation is {eligible!r}")
            if decision["disposition"] in (Disposition.NO_DEFICIT_OBSERVED, Disposition.DEFICIT_REPRODUCED):
                threshold_metric = (payload_prereg.get("threshold") or {}).get("metric_id")
                operator = (payload_prereg.get("threshold") or {}).get("operator")
                bound = (payload_prereg.get("threshold") or {}).get("value")
                if isinstance(operator, str) and operator in _THRESHOLD_OPERATORS \
                        and isinstance(bound, (int, float)) and not isinstance(bound, bool):
                    values = [float(cell["value"]) for cell in cells
                              if cell.get("usable") and cell.get("metric_id") == threshold_metric
                              and cell.get("availability") == "OBSERVED"
                              and cell.get("value") is not None]
                    if values:
                        pattern = {_crossed(value, operator, float(bound)) for value in values}
                        claimed_clean = decision["disposition"] is Disposition.NO_DEFICIT_OBSERVED
                        if claimed_clean and True in pattern and len(pattern) > 1:
                            _refuse(failures, "SUMMARY_MISMATCH",
                                    "the recomputed threshold-metric summary is not uncrossed")
                        if not claimed_clean and pattern == {False}:
                            _refuse(failures, "SUMMARY_MISMATCH",
                                    "the recomputed threshold-metric summary is not crossed")
    except Exception as error:  # noqa: BLE001 - a verifier must never crash on bad input
        _refuse(failures, "VERIFIER_INTERNAL_ERROR", type(error).__name__)

    return _report(failures, disposition=disposition, protocol=protocol,
                   eligible=eligible if disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION else None)

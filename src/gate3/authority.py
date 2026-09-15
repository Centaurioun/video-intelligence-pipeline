"""Gate-3-local evidence-origin admission protocol (Spec §5-§8).

Design constraints (approved spec):
* no universal provenance record — obligation composition only;
* no stored authority flag — admissibility is derived, never persisted;
* shape-only predicates never confer authority;
* caller-provided scalar equality is necessary and never sufficient;
* missing/unresolvable/mismatched provenance fails closed;
* origin traversal is bounded (depth 2) with cycle refusal;
* this module never calls a caller-supplied method;
* this module never imports a structural predicate.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

# --- origin kinds -----------------------------------------------------------
ORIGIN_NAMED_BYTES = "named_bytes"
ORIGIN_MEASUREMENT_ARTIFACT = "measurement_artifact"
ORIGIN_MAPPING_ARTIFACT = "mapping_artifact"
ORIGIN_MATCH_RELATION = "match_relation"
ORIGIN_VERIFIER_RE_DERIVATION = "verifier_re_derivation"
ORIGIN_RUNNER_EXECUTION_RECORD = "runner_execution_record"

#: Origin kinds that terminate bounded traversal: they are content-addressed
#: directly (named bytes by re-hashing; the runner collection by its own digest).
TERMINAL_ORIGIN_KINDS = (ORIGIN_NAMED_BYTES, ORIGIN_RUNNER_EXECUTION_RECORD)

ORIGIN_DEPTH_BOUND = 2

# --- fail-closed reason vocabulary (Spec §5.3) ------------------------------
R_ORIGIN_UNRESOLVED = "AUTHORITY_ORIGIN_UNRESOLVED"
R_ORIGIN_NOT_PRESENT = "AUTHORITY_ORIGIN_NOT_PRESENT"
R_ORIGIN_KIND_NOT_ADMITTED = "AUTHORITY_ORIGIN_KIND_NOT_ADMITTED"
R_ORIGIN_RESOLUTION_FAILED = "AUTHORITY_ORIGIN_RESOLUTION_FAILED"
R_SUBJECT_MISMATCH = "AUTHORITY_SUBJECT_MISMATCH"
R_ATTRIBUTION_NOT_INDEPENDENT = "AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT"
R_EVIDENCE_NOT_OBSERVED = "AUTHORITY_EVIDENCE_NOT_OBSERVED"
R_REPLAY_FAILED = "AUTHORITY_REPLAY_FAILED"
R_EVIDENCE_DIGEST_ABSENT = "AUTHORITY_EVIDENCE_DIGEST_ABSENT"
R_EVIDENCE_DIGEST_MISMATCH = "AUTHORITY_EVIDENCE_DIGEST_MISMATCH"
R_ORIGIN_CYCLE = "AUTHORITY_ORIGIN_CYCLE"
R_ORIGIN_DEPTH_EXCEEDED = "AUTHORITY_ORIGIN_DEPTH_EXCEEDED"
R_ORIGIN_ALIAS_FORBIDDEN = "AUTHORITY_ORIGIN_ALIAS_FORBIDDEN"


@dataclass(frozen=True)
class Origin:
    """A resolved, typed origin. ``resolved_digest`` is computed by the CONSUMER."""
    kind: str
    ref: str
    resolved_digest: str


@dataclass(frozen=True)
class Refusal:
    reason: str
    detail: str | None = None


@dataclass(frozen=True)
class Admission:
    admitted: bool
    origin: Origin | None
    evidence_digest: str | None
    refusal: Refusal | None


def refuse(reason: str, detail: str | None = None) -> Refusal:
    return Refusal(reason=reason, detail=detail)


def is_refusal(value) -> bool:
    return isinstance(value, Refusal)


def _reject_non_finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("canonical_json refuses NaN/Infinity")
    if isinstance(value, dict):
        for v in value.values():
            _reject_non_finite(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _reject_non_finite(v)


def canonical_json(value) -> str:
    """Deterministic canonical JSON (Spec §15.3).

    Sorted keys, compact separators, UTF-8, sequence order preserved, sets sorted
    by the caller, NaN/Infinity refused.
    """
    _reject_non_finite(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

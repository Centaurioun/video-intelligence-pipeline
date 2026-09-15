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


_ORIGIN_FIELD_CANDIDATES = ("origin", "byte_authority", "mapping_artifact_ref", "match_relation_ref",
                            "verifier_attestation_ref", "run_evidence_ref")


def _declared_origin(record) -> tuple[str, str] | None:
    """The record's declared origin as ``(kind, ref)``, or ``None``."""
    if not isinstance(record, dict):
        return None
    raw = record.get("origin")
    if isinstance(raw, dict):
        kind = raw.get("kind")
        ref = raw.get("ref")
        if isinstance(kind, str) and kind.strip() and isinstance(ref, str) and ref.strip():
            return kind, ref
    return None


def resolve_origin(record, *, consumer: str, admitted_kinds, resolver) -> "Origin | Refusal":
    """Resolve a record's declared origin for one consumer (Spec §5.4, §6 O-1)."""
    declared = _declared_origin(record)
    if declared is None:
        return refuse(R_ORIGIN_NOT_PRESENT)
    kind, ref = declared
    if kind not in tuple(admitted_kinds):
        return refuse(R_ORIGIN_KIND_NOT_ADMITTED, detail=kind)
    resolved = resolver.get((kind, ref)) if hasattr(resolver, "get") else None
    if not isinstance(resolved, str) or not resolved:
        return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_REF_UNRESOLVED")
    return Origin(kind=kind, ref=ref, resolved_digest=resolved)


def traverse_origins(start_ref, *, kind_of, resolver, parent_of) -> "tuple[Origin, ...] | Refusal":
    """Bounded, cycle-refusing origin traversal (Spec §7.3).

    Depth bound is ``ORIGIN_DEPTH_BOUND``; terminal kinds are
    ``TERMINAL_ORIGIN_KINDS``. Any revisit refuses with ``R_ORIGIN_CYCLE``.
    """
    out: list[Origin] = []
    visited: set[tuple[str, str]] = set()
    ref = start_ref
    depth = 0
    while ref is not None:
        kind = kind_of(ref)
        if not isinstance(kind, str) or not kind:
            return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_KIND_UNKNOWN")
        key = (kind, ref)
        if key in visited:
            return refuse(R_ORIGIN_CYCLE, detail=ref)
        visited.add(key)
        digest = resolver(key[0], ref) if callable(resolver) else None
        if not isinstance(digest, str) or not digest:
            return refuse(R_ORIGIN_RESOLUTION_FAILED, detail="ORIGIN_REF_UNRESOLVED")
        out.append(Origin(kind=kind, ref=ref, resolved_digest=digest))
        if kind in TERMINAL_ORIGIN_KINDS:
            return tuple(out)
        depth += 1
        if depth > ORIGIN_DEPTH_BOUND:
            return refuse(R_ORIGIN_DEPTH_EXCEEDED, detail=f"depth>{ORIGIN_DEPTH_BOUND}")
        ref = parent_of(ref)
    return tuple(out)

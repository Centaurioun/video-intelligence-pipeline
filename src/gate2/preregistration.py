"""Sealing and verification for the closed Gate-2 preregistration record."""

from __future__ import annotations

import hashlib
import platform
import subprocess
from pathlib import Path
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate2.contracts import (
    PREREGISTRATION_SCHEMA_VERSION,
    DecisionResult,
    Disposition,
    ProtocolCheck,
    ProtocolValidity,
    SealedPreregistration,
    UnsupportedSchemaVersionError,
    _validate_preregistration_payload,
    seal_preregistration as _seal,
    validate_blocked_pre_attempt_state,
    validate_candidate_mechanisms,
    verify_preregistration as _verify,
)

_GATE2_IDENTITY_SURFACE = ("src/gate2", "schemas/gate2")


# Root L's CONSUMED operational substrate product revision: the Root-K
# operational substrate this tree actually builds on (K_SUBSTRATE_PRODUCT_SHA).
#
# The historical schema field name ``root_c_commit`` is RETAINED for structural
# fidelity with the approved Root-F schema; that field now carries the Root-K
# operational substrate revision consumed by Root L.  The SUPERSEDED Root-C
# baseline was 6ce41c7a9204eadace99b552af2b384a78a2cafb.
CONSUMED_SUBSTRATE_BASELINE_SHA = "ba4e0f84d957c048fd77f6b48e32506fd5975b73"

# Historical name kept as an import alias so salvaged Root-F imports keep working.
ROOT_C_BASELINE_SHA = CONSUMED_SUBSTRATE_BASELINE_SHA
GOVERNED_ARTIFACT_TYPES = (
    "preregistration", "workload", "attempts", "observations",
    "fault_recovery", "decision", "bundle",
)
_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class PreconditionUnmetError(ValueError):
    """In-memory signal that a required artifact policy decision is not ALLOW."""

    disposition = Disposition.PRECONDITION_UNMET


_PAIR_FIELDS = (
    "protocol_version", "workload_generator", "workload_version", "seed", "scenario",
    "fixture_digests", "dimension_bounds", "expected_run_ids", "expected_attempt_ids",
    "fresh_process_requirements", "fault_point", "fault_schedule", "fault_injection_confirmation",
    "metrics", "threshold", "runtime_identity", "environment_identity",
    "configuration_identity", "resource_bounds",
)


def _paired_field_digest(value: object) -> str:
    """Canonical digest of one paired preregistration field value.

    The candidate/baseline pairing comparison is identity-bound rather than
    Python-``==``-bound: ``100`` and ``100.0`` compare equal numerically but are
    different canonical bytes, so a candidate that pairs against a baseline
    whose sealed digest differs is a drift.
    """
    return digest_bytes(canonical_bytes(value))


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
    )
    return result.stdout.strip()


def resolve_execution_identity() -> tuple[str, str]:
    """Return clean HEAD and a sorted path/content identity for committed Gate-2 files.

    Decision D-L-12: the cleanliness precondition is scoped to the Gate-2 identity
    surface (``src/gate2`` + ``schemas/gate2``) only.  The workspace legitimately
    carries pre-existing untracked paths that Root L must preserve and must not
    commit; those are not part of the preregistered execution identity.  The
    committed identity digest keeps its unchanged scope: every Gate-2 path at HEAD
    in sorted order, hashed per path, then digested over the canonical identities.
    """
    root = _REPOSITORY_ROOT
    dirty = _git(root, "status", "--porcelain", "--untracked-files=all", "--", *_GATE2_IDENTITY_SURFACE)
    if dirty:
        raise ValueError("the committed Gate-2 identity surface (src/gate2, schemas/gate2) must be clean")
    commit = _git(root, "rev-parse", "HEAD")
    paths = _git(root, "ls-tree", "-r", "--name-only", commit, "--", *_GATE2_IDENTITY_SURFACE).splitlines()
    identities = []
    for relative_path in sorted(paths):
        content = subprocess.run(
            ["git", "-C", str(root), "show", f"{commit}:{relative_path}"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout
        identities.append({"path": relative_path, "sha256": hashlib.sha256(content).hexdigest()})
    if not identities:
        raise ValueError("committed Gate-2 source/schema identity is empty")
    return commit, digest_bytes(canonical_bytes(identities))


def artifact_policy_allowed(payload: Mapping[str, object]) -> bool:
    """Report whether every governed artifact has an effective ALLOW decision."""
    if not isinstance(payload, Mapping):
        return False
    refs = payload.get("artifact_policy_refs")
    if not isinstance(refs, Mapping) or set(refs) != set(GOVERNED_ARTIFACT_TYPES):
        return False
    return all(
        isinstance(ref, Mapping)
        and set(ref) == {"decision", "decision_id"}
        and ref.get("decision") == "ALLOW"
        and isinstance(ref.get("decision_id"), str)
        and bool(ref["decision_id"].strip())
        for ref in refs.values()
    )


def _validate_task_identity(payload: Mapping[str, object], *, resolve: bool = True) -> None:
    execution_commit = payload.get("execution_commit")
    root_c_commit = payload.get("root_c_commit")
    if (not isinstance(execution_commit, str) or len(execution_commit) != 40
            or any(ch not in "0123456789abcdef" for ch in execution_commit)):
        raise ValueError("execution_commit must be a lowercase full Git SHA")
    if execution_commit == root_c_commit:
        raise ValueError("execution_commit and the consumed operational substrate revision must be distinct")
    if root_c_commit != CONSUMED_SUBSTRATE_BASELINE_SHA:
        raise ValueError(
            "root_c_commit must match the consumed Root-K operational substrate revision "
            f"{CONSUMED_SUBSTRATE_BASELINE_SHA} (the historical field name is retained for structural fidelity)"
        )
    if resolve:
        actual_commit, actual_digest = resolve_execution_identity()
        if execution_commit != actual_commit:
            raise ValueError("execution_commit drifted from clean committed Root-F HEAD")
        if payload.get("execution_digest") != actual_digest:
            raise ValueError("execution_digest does not match sorted committed Gate-2 path identities")


def _validate_runtime_identity(payload: Mapping[str, object]) -> None:
    identity = payload["runtime_identity"]
    actual = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }
    for name, expected in identity.items():
        if name in actual and isinstance(expected, str) and expected != actual[name]:
            raise ValueError(f"runtime_identity drift for {name}")


def _validate(payload: Mapping[str, object], *, resolve: bool = True) -> dict:
    if not isinstance(payload, Mapping):
        raise TypeError("preregistration payload must be a mapping")
    if not artifact_policy_allowed(payload):
        raise PreconditionUnmetError("PRECONDITION_UNMET: effective ALLOW missing for a governed artifact")
    result = _validate_preregistration_payload(payload)
    _validate_task_identity(result, resolve=resolve)
    _validate_runtime_identity(result)
    if not artifact_policy_allowed(result):
        raise ValueError("effective ALLOW decision required for every governed artifact type")
    metric_ids = {metric["metric_id"] for metric in result["metrics"]}
    for dimension, bounds in result["dimension_bounds"].items():
        if (not isinstance(dimension, str) or not dimension.strip()
                or not isinstance(bounds, Mapping) or set(bounds) != {"minimum", "maximum"}
                or any(not isinstance(bounds[key], int) or isinstance(bounds[key], bool) or bounds[key] < 0
                       for key in ("minimum", "maximum"))
                or bounds["maximum"] < bounds["minimum"]):
            raise ValueError("dimension bounds must be closed nonnegative minimum/maximum pairs")
    for name, bound in result["resource_bounds"].items():
        if (not isinstance(name, str) or not name.strip() or isinstance(bound, bool)
                or not isinstance(bound, (int, float)) or bound < 0):
            raise ValueError("resource bounds must be named nonnegative numeric limits")
    threshold = result["threshold"]
    if set(threshold) != {"metric_id", "operator", "value"} or threshold["metric_id"] not in metric_ids:
        raise ValueError("threshold must bind one preregistered metric, operator, and value")
    if threshold["operator"] not in {"lt", "lte", "gt", "gte", "eq"}:
        raise ValueError("threshold operator is not in the closed protocol set")
    if isinstance(threshold["value"], bool) or not isinstance(threshold["value"], (int, float)):
        raise ValueError("threshold value must be numeric")
    # Decisions D-L-3 and D-L-4: the candidate-mechanism map and the blocked
    # pre-attempt-state permission are independently re-closed here in the
    # payload validation path, not only in the frozen contract validator.
    validate_candidate_mechanisms(result["candidate_mechanisms"])
    validate_blocked_pre_attempt_state(result["blocked_pre_attempt_state"])
    # Existing Task-1 records have no field that can distinguish a baseline from a
    # candidate or carry a preselected intervention. Unknown fields are rejected by
    # the frozen constructor above; no inferred candidate semantics are added here.
    return result


def seal_preregistration(payload: Mapping[str, object]) -> SealedPreregistration:
    """Validate and canonically seal one immutable preregistration generation."""
    validated = _validate(payload)
    return _seal(validated)


def verify_preregistration(value: SealedPreregistration) -> ProtocolCheck:
    """Recheck digest, code identity, consumed substrate pin, and known runtime identity fields."""
    if not isinstance(value, SealedPreregistration):
        raise TypeError("value must be SealedPreregistration")
    base_check = _verify(value)
    if base_check.validity is ProtocolValidity.INVALID:
        return base_check
    failures = []
    try:
        _validate(value.payload)
    except (TypeError, ValueError) as error:
        failures.append(str(error))
    if failures:
        return ProtocolCheck(
            base_check.check_id, ProtocolValidity.INVALID, tuple(failures),
            base_check.preregistration_id, base_check.run_id,
        )
    return base_check


def amend_preregistration(
    parent: SealedPreregistration, payload: Mapping[str, object]
) -> SealedPreregistration:
    """Seal a linked new generation without changing the parent record."""
    check = verify_preregistration(parent)
    if check.validity is not ProtocolValidity.VALID:
        raise ValueError("cannot amend an invalid parent preregistration")
    if not isinstance(payload, Mapping):
        raise TypeError("amendment payload must be a mapping")
    if payload.get("parent_generation_id") != parent.payload["generation_id"]:
        raise ValueError("amendment must link the exact parent generation ID")
    if payload.get("generation_id") == parent.payload["generation_id"]:
        raise ValueError("amendment must create a new generation ID")
    if payload.get("preregistration_id") == parent.payload["preregistration_id"]:
        raise ValueError("amendment must create a new preregistration ID")
    parent_bytes = canonical_bytes(parent.payload)
    child = seal_preregistration(payload)
    if canonical_bytes(parent.payload) != parent_bytes:  # pragma: no cover
        raise AssertionError("parent preregistration changed during amendment")
    return child


def validate_candidate_pair(
    candidate: SealedPreregistration,
    baseline: SealedPreregistration,
    baseline_decision: DecisionResult,
) -> None:
    """Validate a candidate against the exact passed eligible baseline records.

    Candidate status is contextual: the frozen payload has no candidate-role field.
    This helper therefore accepts the baseline and its decision as explicit inputs.
    """
    candidate_check = verify_preregistration(candidate)
    baseline_check = verify_preregistration(baseline)
    if candidate_check.validity is not ProtocolValidity.VALID or baseline_check.validity is not ProtocolValidity.VALID:
        raise ValueError("candidate and baseline preregistrations must both verify")
    if not isinstance(baseline_decision, DecisionResult):
        raise TypeError("baseline_decision must be a DecisionResult")
    if (baseline_decision.validity is not ProtocolValidity.VALID
            or baseline_decision.disposition is not Disposition.ELIGIBLE_FOR_LATER_EVALUATION
            or not baseline_decision.eligible_candidate_id
            or len(set(baseline_decision.supporting_attempt_ids)) < 3
            or not set(baseline_decision.supporting_attempt_ids) <= set(baseline.payload["expected_attempt_ids"])):
        raise ValueError("candidate comparison requires an eligible baseline decision with three linked attempts")
    if candidate.payload["parent_generation_id"] != baseline.payload["generation_id"]:
        raise ValueError("candidate must link the exact baseline generation")
    for field in _PAIR_FIELDS:
        if _paired_field_digest(candidate.payload[field]) != _paired_field_digest(baseline.payload[field]):
            raise ValueError(f"candidate pairing drift in {field}")


__all__ = [
    "CONSUMED_SUBSTRATE_BASELINE_SHA", "GOVERNED_ARTIFACT_TYPES", "PREREGISTRATION_SCHEMA_VERSION",
    "PreconditionUnmetError", "ROOT_C_BASELINE_SHA", "UnsupportedSchemaVersionError",
    "amend_preregistration", "artifact_policy_allowed", "resolve_execution_identity",
    "seal_preregistration", "validate_candidate_pair", "verify_preregistration",
]

"""Pure, fail-closed Gate-2 decision reducer (Root-L Task 7).

``derive_disposition`` is a TOTAL FUNCTION of exactly three frozen, digest-sealed,
strict-closed records -- the sealed preregistration, the widened
``contracts.AccountingSummary`` (decision D-L-1) and a sequence of
``contracts.RecoveryAssessment`` (decision D-L-2).  The three-argument signature
is what makes the anti-override guarantee structural: there is no fourth
parameter through which free text, a policy state, a candidate map, or a
preselected mechanism could arrive after the outcome was observed.  The
candidate map is DATA frozen inside the sealed preregistration
(``candidate_mechanisms``, decision D-L-3), so it can only be PREREGISTERED,
never selected at decision time.

Precedence lattice -- strict total order, FIRST TRUE WINS, later predicates are
NOT evaluated; exactly one ``Disposition`` is returned:

1. ``PRECONDITION_UNMET`` -- a governed artifact type has no effective ALLOW
   policy decision (defensive re-check; the canonical producer is
   ``seal_preregistration``'s ``PreconditionUnmetError``).
2. ``INVALID_PROTOCOL`` -- identity drift, arm mismatch, missing/forged digest,
   fixture tamper, post-hoc threshold, wrong fault point, harness malfunction,
   or a run-level ``protocol_valid`` claim of False.
3. ``INSUFFICIENT_EVIDENCE`` -- a required observation or repetition is absent;
   ``NOT_OBSERVED`` is the triggering availability status, never a disposition,
   never a zero, and never a clean negative.
4. ``NO_DEFICIT_OBSERVED`` | ``DEFICIT_REPRODUCED``.
5. ``CLASSIFICATION_AMBIGUOUS`` | ``NO_MECHANISM_MAPPED``.
6. ``ELIGIBLE_FOR_LATER_EVALUATION`` -- terminal; NEVER adoption authority.

Deficit rule: at least ``MIN_INDEPENDENT_ATTEMPTS`` (3) INDEPENDENT valid
attempts with FRESH process identities and the SAME preregistered boundary
direction in every attempt, with preserved denominator and failure accounting
and a unique surviving causal classification.  The same frozen floor is applied
to the clean-negative direction, so a 1- or 2-attempt uncrossed run is
``INSUFFICIENT_EVIDENCE``.  A mixed boundary direction (some attempts cross,
some do not) lands at ``CLASSIFICATION_AMBIGUOUS`` with
``AMBIGUOUS_MIXED_BOUNDARY_DIRECTION``, never at ``INSUFFICIENT_EVIDENCE``.

Three independent fresh-process attempts demonstrate REPEATABILITY ONLY.  The
reducer emits NO failure-rate, proportion, distribution, statistical,
production, archive, or durability claim anywhere, and no field of
``DecisionResult`` can express one.

Purity: no filesystem, network, environment, clock, randomness, git, or
subprocess access; the inputs are never mutated; identical inputs always
produce an equal ``DecisionResult``.  ``verify_preregistration`` is deliberately
NOT called here because it resolves the committed git identity; the digest is
re-verified locally and purely instead (``_payload_digest``).

Reasons: ``DecisionResult.reasons`` keeps its frozen ``Tuple[str, ...]`` type
(decision D-L-5) and every string must match ``REASON_PATTERN`` and begin with a
code drawn from the closed, module-owned ``REASON_CODES`` set.  Free narrative
text is therefore impossible; the winning code comes first and
``DETAIL_*`` entries carry identities in a closed grammar.
"""

from __future__ import annotations

import re

from collections.abc import Mapping as _MappingABC, Sequence as _SequenceABC
from types import MappingProxyType
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

from gate0.identity import validate_digest
from gate2.contracts import (
    PREREGISTRATION_REQUIRED_FIELDS,
    AccountingSummary,
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    DecisionResult,
    Disposition,
    MetricSummary,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    SealedPreregistration,
    _payload_digest,
)
from gate2.preregistration import artifact_policy_allowed

RULE_VERSION = "gate2-decision-v1"
"""Frozen decision-rule generation.  Never derived from, or influenced by, any input."""

MIN_INDEPENDENT_ATTEMPTS = 3
"""Frozen repetition/independence floor bound into ``RULE_VERSION``.

It is a MODULE CONSTANT, never a preregistration-tunable field, so no
preregistration can lower the floor to manufacture a clean negative or a deficit.
"""

DECISION_SCHEMA_VERSION = "1.0"
DECISION_RECORD_TYPE = "DECISION"

THRESHOLD_OPERATORS = ("lt", "lte", "gt", "gte", "eq")
"""Closed preregistered threshold-operator set (no second direction member)."""

DIRECTION_BY_OPERATOR = MappingProxyType(
    {"lt": "BELOW", "lte": "BELOW", "gt": "ABOVE", "gte": "ABOVE", "eq": "EXACT"}
)
"""The ONLY derivation of a boundary direction: a pure function of the operator."""

DISPOSITION_VALUES = tuple(member.value for member in Disposition)
"""The frozen closed eight-value Disposition vocabulary, in declaration order."""

REASON_PATTERN = r"^[A-Z][A-Z0-9_]*(:[A-Za-z0-9_.:-]+)*$"
"""The closed reason grammar every ``DecisionResult.reasons`` entry must match."""

REASON_CODES = frozenset({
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
"""Closed, module-owned reason-code set.  A reason may never begin with anything else."""

REASON_LEVELS = MappingProxyType({
    "PRECONDITION_POLICY_DENIED": 1,
    "PRECONDITION_REQUIRED_MISSING": 1,
    "INVALID_IDENTITY_DRIFT": 2,
    "INVALID_POSTHOC_THRESHOLD": 2,
    "INVALID_WRONG_FAULT_POINT": 2,
    "INVALID_FIXTURE_TAMPER": 2,
    "INVALID_MISSING_DIGEST": 2,
    "INVALID_ARM_MISMATCH": 2,
    "INVALID_HARNESS_MALFUNCTION": 2,
    "INVALID_PROTOCOL_ACCOUNTING": 2,
    "INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED": 3,
    "INSUFFICIENT_REPETITIONS": 3,
    "INSUFFICIENT_INDEPENDENCE": 3,
    "INSUFFICIENT_DENOMINATOR": 3,
    "INSUFFICIENT_FAILURE_ACCOUNTING": 3,
    "OUTCOME_CLEAN_NEGATIVE": 4,
    "OUTCOME_DEFICIT_REPRODUCED": 4,
    "AMBIGUOUS_MIXED_BOUNDARY_DIRECTION": 5,
    "AMBIGUOUS_CAUSE_NOT_UNIQUE": 5,
    "AMBIGUOUS_MULTIPLE_MECHANISMS": 5,
    "NO_MECHANISM_MAPPED": 5,
    "ELIGIBLE_CANDIDATE_SUPPORTED": 6,
    "DETAIL_METRIC": 0,
    "DETAIL_ATTEMPT": 0,
    "DETAIL_CAUSE": 0,
    "DETAIL_MECHANISM": 0,
})
"""Level of each reason code: 1-6 for a winning code, 0 for a detail-only code."""

REASON_CODE_PATTERN = "^(?:" + "|".join(sorted(REASON_CODES)) + ")(?::[A-Za-z0-9_.:-]+)*$"
"""The closed-code form of ``REASON_PATTERN``; the deployed schema carries this pattern."""

_REASON = re.compile(REASON_PATTERN)

DECISION_DOCUMENT_FIELDS = (
    "schema_version", "record_type", "rule_version", "validity", "disposition",
    "eligible_candidate_id", "reasons", "supporting_attempt_ids",
)
"""The exact strict-closed key set of one serialized decision record."""

_INVALID_VALIDITY = (Disposition.PRECONDITION_UNMET, Disposition.INVALID_PROTOCOL)
_SATISFIED_BY_OPERATOR = {
    "lt": lambda value, bound: value < bound,
    "lte": lambda value, bound: value <= bound,
    "gt": lambda value, bound: value > bound,
    "gte": lambda value, bound: value >= bound,
    "eq": lambda value, bound: value == bound,
}


def boundary_direction(operator: str) -> str:
    """Derive the one boundary-direction label of a closed threshold operator."""
    try:
        return DIRECTION_BY_OPERATOR[operator]
    except (KeyError, TypeError):
        raise ValueError("threshold operator is not in the closed protocol set") from None


def _check_reasons(reasons: Tuple[str, ...]) -> None:
    """Fail closed if any emitted reason escapes the closed grammar or code set."""
    for reason in reasons:
        if not isinstance(reason, str) or _REASON.fullmatch(reason) is None:
            raise ValueError("decision reason does not match the closed reason grammar")
        if reason.split(":", 1)[0] not in REASON_CODES:
            raise ValueError("decision reason does not begin with a closed reason code")


def _build(
    disposition: Disposition,
    *,
    winner: str,
    attempt_ids: Tuple[str, ...] = (),
    metrics: Tuple[str, ...] = (),
    causes: Tuple[str, ...] = (),
    mechanisms: Tuple[str, ...] = (),
    winner_detail: Optional[str] = None,
    eligible_candidate_id: Optional[str] = None,
) -> DecisionResult:
    """Assemble the single winning decision record for one lattice level."""
    validity = ProtocolValidity.INVALID if disposition in _INVALID_VALIDITY else ProtocolValidity.VALID
    details = set()
    for metric_id in metrics:
        details.add(f"DETAIL_METRIC:{metric_id}")
    for attempt_id in attempt_ids:
        details.add(f"DETAIL_ATTEMPT:{attempt_id}")
    for cause_id in causes:
        details.add(f"DETAIL_CAUSE:{cause_id}")
    for mechanism_id in mechanisms:
        details.add(f"DETAIL_MECHANISM:{mechanism_id}")
    entry = winner if winner_detail is None else f"{winner}:{winner_detail}"
    reasons = (entry,) + tuple(sorted(details))
    _check_reasons(reasons)
    return DecisionResult(validity, disposition, eligible_candidate_id, reasons, tuple(attempt_ids), RULE_VERSION)


def _level1_reason(preregistration: SealedPreregistration) -> Optional[str]:
    """Defensive level-1 re-check: closed payload, synthetic-local scope, ALLOW policy."""
    payload = getattr(preregistration, "payload", None)
    if not isinstance(payload, _MappingABC):
        return "PRECONDITION_REQUIRED_MISSING"
    if set(payload) != set(PREREGISTRATION_REQUIRED_FIELDS):
        return "PRECONDITION_REQUIRED_MISSING"
    if payload.get("scope") != Scope.SYNTHETIC_LOCAL.value:
        return "PRECONDITION_REQUIRED_MISSING"
    if not artifact_policy_allowed(payload):
        return "PRECONDITION_POLICY_DENIED"
    return None


def _level2_reason(
    preregistration: SealedPreregistration,
    accounting: AccountingSummary,
    assessments: Tuple[RecoveryAssessment, ...],
) -> Optional[str]:
    """Level-2 invalidity causes, in a fixed deterministic order (first true wins)."""
    payload = preregistration.payload
    try:
        validate_digest(getattr(preregistration, "digest", None))
        if _payload_digest(payload) != preregistration.digest:
            return "INVALID_MISSING_DIGEST"
    except (TypeError, ValueError):
        return "INVALID_MISSING_DIGEST"

    expected_attempts = set(payload["expected_attempt_ids"])
    expected_runs = set(payload["expected_run_ids"])
    observed_attempts = set(accounting.observed_attempt_ids)
    for record in accounting.attempts:
        if record.preregistration_id is not None and record.preregistration_id != payload["preregistration_id"]:
            return "INVALID_IDENTITY_DRIFT"
    for record in accounting.attempts:
        if (record.attempt_id not in expected_attempts
                or record.attempt_id not in observed_attempts
                or record.run_id not in expected_runs):
            return "INVALID_ARM_MISMATCH"

    metric_specs = {metric["metric_id"]: metric for metric in payload["metrics"]}
    fixture_digests = set(payload["fixture_digests"].values())
    for metric_id in sorted(accounting.metric_summaries):
        summary = accounting.metric_summaries[metric_id]
        spec = metric_specs.get(metric_id)
        if spec is None or summary.unit != spec["unit"]:
            return "INVALID_FIXTURE_TAMPER"
        for row in summary.raw_observations:
            if row.source_digest not in fixture_digests or row.derivation != spec["derivation"]:
                return "INVALID_FIXTURE_TAMPER"

    threshold = payload["threshold"]
    if (not isinstance(threshold, _MappingABC)
            or set(threshold) != {"metric_id", "operator", "value"}
            or threshold.get("metric_id") not in metric_specs
            or threshold.get("operator") not in THRESHOLD_OPERATORS
            or isinstance(threshold.get("value"), bool)
            or not isinstance(threshold.get("value"), (int, float))):
        return "INVALID_POSTHOC_THRESHOLD"

    fault_point = payload["fault_point"]
    for item in assessments:
        if item.observed_fault_point is not None and item.observed_fault_point != fault_point:
            return "INVALID_WRONG_FAULT_POINT"
    for item in assessments:
        if item.harness_failed:
            return "INVALID_HARNESS_MALFUNCTION"
    if accounting.protocol_valid is not True:
        return "INVALID_PROTOCOL_ACCOUNTING"
    return None


def _missing_required_metrics(
    preregistration: SealedPreregistration, accounting: AccountingSummary
) -> Tuple[str, ...]:
    """Required metrics whose VALID COMPLETED attempt cells are absent or NOT_OBSERVED.

    The reducer derives this itself rather than trusting
    ``required_observations_complete``: a required cell that is NOT_OBSERVED is an
    honest omission, never a value and never a clean negative.  An OPTIONAL metric
    never breaks completeness.
    """
    missing = []
    for spec in preregistration.payload["metrics"]:
        if not spec["required"]:
            continue
        metric_id = spec["metric_id"]
        summary = accounting.metric_summaries.get(metric_id)
        if summary is None:
            missing.append(metric_id)
            continue
        available = {
            row.attempt_id for row in summary.raw_observations
            if row.availability is Availability.OBSERVED
        }
        for record in accounting.attempts:
            if (record.validity is ProtocolValidity.VALID
                    and record.terminal_state is AttemptTerminalState.COMPLETED
                    and record.attempt_id not in available):
                missing.append(metric_id)
                break
    return tuple(missing)


def _absent_required_recovery(
    preregistration: SealedPreregistration,
    accounting: AccountingSummary,
    assessments: Tuple[RecoveryAssessment, ...],
) -> bool:
    """Whether a required fault-injection observation is ABSENT (level 3, not level 2).

    An unconfirmed injection is missing evidence, not protocol invalidity; a wrong
    fault point and a harness malfunction are handled at level 2.
    """
    confirmation = preregistration.payload["fault_injection_confirmation"]
    if not isinstance(confirmation, _MappingABC) or confirmation.get("required") is not True:
        return False
    fault_point = preregistration.payload["fault_point"]
    needed = {
        record.attempt_id for record in accounting.attempts
        if record.validity is ProtocolValidity.VALID
        and record.terminal_state is AttemptTerminalState.COMPLETED
    }
    if not needed:
        return True
    confirmed = {
        item.attempt_id for item in assessments
        if item.injection_confirmed and not item.harness_failed
        and item.observed_fault_point == fault_point
    }
    return not needed <= confirmed


def _threshold_values(
    preregistration: SealedPreregistration, accounting: AccountingSummary
) -> Dict[str, float]:
    """OBSERVED values of the one preregistered threshold metric, keyed by attempt."""
    metric_id = preregistration.payload["threshold"]["metric_id"]
    summary = accounting.metric_summaries.get(metric_id)
    if summary is None:
        return {}
    return {
        row.attempt_id: row.value for row in summary.raw_observations
        if row.availability is Availability.OBSERVED
    }


def _decisive_records(
    preregistration: SealedPreregistration,
    accounting: AccountingSummary,
    values: Mapping[str, float],
) -> Tuple[AttemptRecord, ...]:
    """The independent decisive attempt set: fresh, valid, completed, observed.

    Deduplicated on ``process_id`` (one attempt per independent process, keeping
    the lexicographically smallest attempt identity) and sorted lexicographically.
    """
    fresh = preregistration.payload["fresh_process_requirements"]
    candidates = sorted(
        (record for record in accounting.attempts
         if record.validity is ProtocolValidity.VALID
         and record.terminal_state is AttemptTerminalState.COMPLETED
         and record.attempt_id in values
         and fresh.get(record.attempt_id) is True),
        key=lambda record: record.attempt_id,
    )
    by_process: Dict[str, AttemptRecord] = {}
    for record in candidates:
        by_process.setdefault(record.process_id, record)
    return tuple(sorted(by_process.values(), key=lambda record: record.attempt_id))


def _crossed(value: float, operator: str, bound: float) -> bool:
    """Whether one observed attempt value CROSSES the preregistered boundary.

    Crossing means the preregistered requirement is VIOLATED: with operator
    ``lte`` and bound 90 the protocol requires ``value <= 90``, so 40, 44 and 52
    are UNCROSSED and 120, 131 and 145 are crossed.  The reduction stays a pure
    arithmetic comparison of one numeric metric value against one preregistered
    numeric bound.
    """
    return not bool(_SATISFIED_BY_OPERATOR[operator](value, bound))


def derive_disposition(
    preregistration: SealedPreregistration,
    accounting: AccountingSummary,
    recovery: Sequence[RecoveryAssessment],
) -> DecisionResult:
    """Reduce one frozen evidence triple to exactly one closed ``Disposition``.

    EXACTLY three arguments, always.  There is no fourth parameter and no
    ``*args``/``**kwargs``: adding one would break the anti-override guarantee
    structurally, because a caller could then inject post-hoc free text or a
    candidate map that no level predicate could refute.
    """
    if not isinstance(preregistration, SealedPreregistration):
        raise TypeError("preregistration must be SealedPreregistration")
    if not isinstance(accounting, AccountingSummary):
        raise TypeError("accounting must be AccountingSummary")
    if isinstance(recovery, (str, bytes)) or not isinstance(recovery, _SequenceABC):
        raise TypeError("recovery must be a sequence of RecoveryAssessment")
    assessments = tuple(recovery)
    if any(not isinstance(item, RecoveryAssessment) for item in assessments):
        raise TypeError("recovery must be a sequence of RecoveryAssessment")

    # ---- level 1: PRECONDITION_UNMET -------------------------------------- #
    level1 = _level1_reason(preregistration)
    if level1 is not None:
        return _build(Disposition.PRECONDITION_UNMET, winner=level1)

    # ---- level 2: INVALID_PROTOCOL --------------------------------------- #
    level2 = _level2_reason(preregistration, accounting, assessments)
    if level2 is not None:
        return _build(Disposition.INVALID_PROTOCOL, winner=level2)

    # ---- level 3: INSUFFICIENT_EVIDENCE ---------------------------------- #
    values = _threshold_values(preregistration, accounting)
    supporting = tuple(
        record.attempt_id for record in _decisive_records(preregistration, accounting, values)
    )
    missing = _missing_required_metrics(preregistration, accounting)
    if accounting.required_observations_complete is not True or missing:
        return _build(
            Disposition.INSUFFICIENT_EVIDENCE,
            winner="INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED",
            attempt_ids=supporting, metrics=missing,
        )
    if _absent_required_recovery(preregistration, accounting, assessments):
        return _build(
            Disposition.INSUFFICIENT_EVIDENCE,
            winner="INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED",
            attempt_ids=supporting,
        )
    if accounting.denominator_conserved is not True:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_DENOMINATOR",
                      attempt_ids=supporting)
    if accounting.failure_accounting_preserved is not True:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_FAILURE_ACCOUNTING",
                      attempt_ids=supporting)

    fresh = preregistration.payload["fresh_process_requirements"]
    completed_valid = tuple(
        record for record in accounting.attempts
        if record.validity is ProtocolValidity.VALID
        and record.terminal_state is AttemptTerminalState.COMPLETED
    )
    if len(completed_valid) < MIN_INDEPENDENT_ATTEMPTS:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_REPETITIONS",
                      attempt_ids=supporting, winner_detail=str(len(completed_valid)))
    observed_completed = tuple(
        record for record in completed_valid if record.attempt_id in values
    )
    if len(observed_completed) < MIN_INDEPENDENT_ATTEMPTS:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_REPETITIONS",
                      attempt_ids=supporting, winner_detail=str(len(observed_completed)))
    fresh_observed = tuple(
        record for record in observed_completed if fresh.get(record.attempt_id) is True
    )
    if len(fresh_observed) < MIN_INDEPENDENT_ATTEMPTS:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_INDEPENDENCE",
                      attempt_ids=supporting, winner_detail=str(len(fresh_observed)))
    processes = {record.process_id for record in fresh_observed}
    if len(processes) < MIN_INDEPENDENT_ATTEMPTS or len(supporting) < MIN_INDEPENDENT_ATTEMPTS:
        return _build(Disposition.INSUFFICIENT_EVIDENCE, winner="INSUFFICIENT_INDEPENDENCE",
                      attempt_ids=supporting, winner_detail=str(len(processes)))

    # ---- level 4: valid outcome ------------------------------------------ #
    operator = preregistration.payload["threshold"]["operator"]
    bound = preregistration.payload["threshold"]["value"]
    directions = {boundary_direction(operator)}
    outcomes = tuple(
        _crossed(values[record.attempt_id], operator, bound)
        for record in _decisive_records(preregistration, accounting, values)
    )
    if not any(outcomes):
        return _build(Disposition.NO_DEFICIT_OBSERVED, winner="OUTCOME_CLEAN_NEGATIVE",
                      attempt_ids=supporting)
    if not all(outcomes) or len(directions) != 1:
        return _build(Disposition.CLASSIFICATION_AMBIGUOUS,
                      winner="AMBIGUOUS_MIXED_BOUNDARY_DIRECTION", attempt_ids=supporting)

    # ---- level 5: causal classification of the reproduced deficit --------- #
    declared = tuple(preregistration.payload["candidate_mechanisms"])
    if not declared:
        return _build(Disposition.NO_MECHANISM_MAPPED, winner="NO_MECHANISM_MAPPED",
                      attempt_ids=supporting)
    supporting_ids = set(supporting)
    supporting_assessments = tuple(
        item for item in assessments if item.attempt_id in supporting_ids
    )
    if not supporting_assessments or not any(item.predicate_results for item in supporting_assessments):
        # No causal predicate evidence exists to classify: the honest, fail-closed
        # terminal here is the level-4 reproduced-deficit outcome, which names no
        # cause, no mechanism, and no eligibility.
        return _build(Disposition.DEFICIT_REPRODUCED, winner="OUTCOME_DEFICIT_REPRODUCED",
                      attempt_ids=supporting)
    causes: list = []
    for mechanism in declared:
        if mechanism["cause_id"] not in causes:
            causes.append(mechanism["cause_id"])
    survivors = [
        cause for cause in causes
        if all(any(name == cause and outcome for name, outcome in item.predicate_results)
               for item in supporting_assessments)
    ]
    if len(survivors) != 1:
        return _build(Disposition.CLASSIFICATION_AMBIGUOUS, winner="AMBIGUOUS_CAUSE_NOT_UNIQUE",
                      attempt_ids=supporting, winner_detail=str(len(survivors)), causes=tuple(causes))
    cause = survivors[0]
    metric_id = preregistration.payload["threshold"]["metric_id"]
    mapped = tuple(
        mechanism["mechanism_id"] for mechanism in declared
        if mechanism["cause_id"] == cause and mechanism["addresses_metric_id"] == metric_id
    )
    if not mapped:
        return _build(Disposition.NO_MECHANISM_MAPPED, winner="NO_MECHANISM_MAPPED",
                      attempt_ids=supporting, causes=(cause,))
    if len(mapped) > 1:
        return _build(Disposition.CLASSIFICATION_AMBIGUOUS, winner="AMBIGUOUS_MULTIPLE_MECHANISMS",
                      attempt_ids=supporting, causes=(cause,), mechanisms=mapped)

    # ---- level 6: ELIGIBLE_FOR_LATER_EVALUATION (never adoption authority) - #
    return _build(
        Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
        winner="ELIGIBLE_CANDIDATE_SUPPORTED",
        attempt_ids=supporting,
        causes=(cause,),
        mechanisms=mapped,
        eligible_candidate_id=mapped[0],
    )


def decision_document(result: DecisionResult) -> Mapping[str, Any]:
    """Serialize one ``DecisionResult`` to the strict-closed decision record."""
    if not isinstance(result, DecisionResult):
        raise TypeError("result must be DecisionResult")
    return MappingProxyType({
        "schema_version": DECISION_SCHEMA_VERSION,
        "record_type": DECISION_RECORD_TYPE,
        "rule_version": result.rule_version,
        "validity": result.validity.value,
        "disposition": result.disposition.value,
        "eligible_candidate_id": result.eligible_candidate_id,
        "reasons": list(result.reasons),
        "supporting_attempt_ids": list(result.supporting_attempt_ids),
    })


def validate_decision_document(document: Mapping[str, Any]) -> DecisionResult:
    """Dependency-free strict-closed validator for the decision record (D-L-9)."""
    if not isinstance(document, _MappingABC):
        raise TypeError("decision document must be a mapping")
    keys = set(document)
    expected = set(DECISION_DOCUMENT_FIELDS)
    if keys != expected:
        raise ValueError(
            f"decision document fields mismatch; missing={sorted(expected - keys)}, "
            f"unknown={sorted(keys - expected)}"
        )
    if (document["schema_version"] != DECISION_SCHEMA_VERSION
            or document["record_type"] != DECISION_RECORD_TYPE):
        raise ValueError("decision document schema version or record type drifted")
    if document["rule_version"] != RULE_VERSION:
        raise ValueError("decision document rule_version is not the frozen literal")
    try:
        validity = ProtocolValidity(document["validity"])
        disposition = Disposition(document["disposition"])
    except ValueError as error:
        raise ValueError("decision document carries a non-closed validity or disposition") from error
    eligible = document["eligible_candidate_id"]
    if eligible is not None and (not isinstance(eligible, str) or not eligible.strip()):
        raise ValueError("eligible_candidate_id must be a nonempty string or null")
    if (eligible is not None) != (disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION):
        raise ValueError("eligible_candidate_id exists if and only if the disposition is eligible")
    reasons = document["reasons"]
    if isinstance(reasons, (str, bytes)) or not isinstance(reasons, (list, tuple)) or not reasons:
        raise ValueError("reasons must be a nonempty sequence of closed reason codes")
    reason_tuple = []
    for reason in reasons:
        if not isinstance(reason, str) or _REASON.fullmatch(reason) is None:
            raise ValueError("reason does not match the closed reason grammar")
        if reason.split(":", 1)[0] not in REASON_CODES:
            raise ValueError("reason does not begin with a closed reason code")
        reason_tuple.append(reason)
    supporting = document["supporting_attempt_ids"]
    if isinstance(supporting, (str, bytes)) or not isinstance(supporting, (list, tuple)):
        raise ValueError("supporting_attempt_ids must be a sequence of attempt identities")
    supporting_tuple = []
    for attempt_id in supporting:
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            raise ValueError("supporting attempt identities must be nonempty strings")
        supporting_tuple.append(attempt_id)
    if len(set(supporting_tuple)) != len(supporting_tuple):
        raise ValueError("supporting attempt identities must be unique")
    return DecisionResult(validity, disposition, eligible, tuple(reason_tuple),
                          tuple(supporting_tuple), RULE_VERSION)


__all__ = [
    "DECISION_DOCUMENT_FIELDS",
    "DECISION_RECORD_TYPE",
    "DECISION_SCHEMA_VERSION",
    "DIRECTION_BY_OPERATOR",
    "DISPOSITION_VALUES",
    "MIN_INDEPENDENT_ATTEMPTS",
    "REASON_CODES",
    "REASON_CODE_PATTERN",
    "REASON_LEVELS",
    "REASON_PATTERN",
    "RULE_VERSION",
    "THRESHOLD_OPERATORS",
    "boundary_direction",
    "decision_document",
    "derive_disposition",
    "validate_decision_document",
]

"""Target 1: NOT_OBSERVED discipline.

NOT_OBSERVED must be an availability/status condition only: never an evidence
class, never a disposition, never a value, never zero, never a clean negative.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import (  # noqa: E402
    attempt_record, emit, not_observed_row, observed_row, record, seal_valid,
)

from gate2.contracts import (  # noqa: E402
    AttemptTerminalState, Availability, Disposition, EvidenceClass, MetricObservation,
    ProtocolValidity, RecoveryAssessment, RootCObservation,
)

C = "2" * 64


def mk(**kw):
    base = dict(
        metric_id="query_latency", unit="ms", value=None, derivation="monotonic-clock",
        source_digest=C, run_id="run-1", attempt_id="attempt-1",
        evidence_class=None, availability=Availability.NOT_OBSERVED,
        reason="committed bytes not row aligned", is_assertion=False,
    )
    base.update(kw)
    return MetricObservation(**base)


def probe(label, expect, fn, verdict="HOLDS", returns_ok=False):
    """verdict is the label used when the call RAISES (the expected outcome)."""
    try:
        value = fn()
    except BaseException as exc:  # noqa: BLE001
        record(label, expect, f"RAISED {type(exc).__name__}: {exc}",
               "DEFECT_missing_rejection" if returns_ok else verdict)
        return None
    record(label, expect, f"RETURNED {value!r}", "HOLDS" if returns_ok else "DEFECT_unexpected_accept")
    return value


# --- 1a reason presence/blankness ---------------------------------------
probe("1a NOT_OBSERVED reason=None", "ValueError", lambda: mk(reason=None))
probe("1b NOT_OBSERVED reason=''", "ValueError", lambda: mk(reason=""))
probe("1c NOT_OBSERVED reason='   ' (whitespace-only)",
      "ValueError (nonempty = stripped nonempty)", lambda: mk(reason="   "),
      verdict="DEFECT_whitespace_reason_accepted")
probe("1d NOT_OBSERVED reason='\\t\\n '", "ValueError", lambda: mk(reason="\t\n "),
      verdict="DEFECT_whitespace_reason_accepted")

# --- 1e value/availability mutual exclusion -----------------------------
probe("1e NOT_OBSERVED value=0.0 (zero)", "ValueError", lambda: mk(value=0.0))
probe("1f NOT_OBSERVED value=0 (int zero)", "ValueError", lambda: mk(value=0))
probe("1g NOT_OBSERVED value=False", "ValueError", lambda: mk(value=False))
probe("1h OBSERVED value=0.0 (legitimate true zero)", "constructed",
      lambda: observed_row("attempt-1", 0.0), returns_ok=True)
probe("1i OBSERVED value=None", "ValueError",
      lambda: observed_row("attempt-1", None))
probe("1j OBSERVED with reason set", "ValueError",
      lambda: observed_row("attempt-1", 1.0, reason="why"))

# --- 1k evidence class / assertion discipline --------------------------
probe("1k NOT_OBSERVED is_assertion=True", "ValueError",
      lambda: mk(is_assertion=True))
probe("1l NOT_OBSERVED evidence_class=MEASURED", "ValueError",
      lambda: mk(evidence_class=EvidenceClass.MEASURED))
probe("1m is_assertion=True evidence_class=None", "ValueError",
      lambda: observed_row("attempt-1", 1.0, is_assertion=True))
probe("1n is_assertion=False evidence_class=MEASURED (non-assertion w/ class)",
      "ValueError", lambda: observed_row("attempt-1", 1.0, evidence_class=EvidenceClass.MEASURED))

# --- 1o value type discipline (numbers only) ---------------------------
probe("1o OBSERVED value='not-a-number' (string)", "TypeError/ValueError (schema: number)",
      lambda: observed_row("attempt-1", "not-a-number"),
      verdict="DEFECT_non_numeric_value_accepted")
probe("1p OBSERVED value=True (bool)", "TypeError (schema: number)",
      lambda: observed_row("attempt-1", True),
      verdict="DEFECT_bool_value_accepted")
probe("1q OBSERVED value=[1.0,2.0] (list)", "TypeError",
      lambda: observed_row("attempt-1", [1.0, 2.0]),
      verdict="DEFECT_non_scalar_value_accepted")

# --- 1r NOT_OBSERVED must not enter the closed vocabularies ------------
probe("1r EvidenceClass('NOT_OBSERVED')", "ValueError",
      lambda: EvidenceClass("NOT_OBSERVED"))
probe("1s Disposition('NOT_OBSERVED')", "ValueError",
      lambda: Disposition("NOT_OBSERVED"))
probe("1t AttemptTerminalState('NOT_STARTED')", "ValueError",
      lambda: AttemptTerminalState("NOT_STARTED"))
probe("1u AttemptTerminalState('NOT_OBSERVED')", "ValueError",
      lambda: AttemptTerminalState("NOT_OBSERVED"))
probe("1v all EvidenceClass members", "no NOT_OBSERVED",
      lambda: sorted(member.value for member in EvidenceClass), returns_ok=True)
probe("1w all Disposition members", "no NOT_OBSERVED",
      lambda: sorted(member.value for member in Disposition), returns_ok=True)

# --- 1x sibling record consistency: RootCObservation strips reason -----
probe("1x contracts.RootCObservation reason='   '", "ValueError (strips)",
      lambda: RootCObservation("obs-1", "run-1", "attempt-1", "generation-1", "rows",
                               None, Availability.NOT_OBSERVED, (), "   "))
probe("1y contracts.RecoveryAssessment reason='   '", "ValueError (strips)",
      lambda: RecoveryAssessment("a-1", "run-1", "attempt-1", (), True,
                                 Availability.NOT_OBSERVED, None, False, False, "   "))

# --- 1z NOT_OBSERVED must not be parsed as an evidence class -----------
def parse_not_observed_evidence():
    from gate2.measurement import parse_measurement_record
    return parse_measurement_record({
        "record_kind": "OBSERVATION", "metric_id": "query_latency", "unit": "ms",
        "value": None, "derivation": "monotonic-clock", "source_digest": C,
        "run_id": "run-1", "attempt_id": "attempt-1",
        "evidence_class": "NOT_OBSERVED", "availability": "NOT_OBSERVED",
        "reason": "unreadable index", "is_assertion": False, "subject_id": None,
        "predicate": None, "value_type": None, "producer": None, "producer_ref": None,
        "input_refs": [], "input_coverage": None, "uncertainty": None,
        "assertion_status": None, "review_refs": [], "retention_refs": [],
    })


probe("1z parse_measurement_record evidence_class='NOT_OBSERVED'", "MeasurementError",
      parse_not_observed_evidence)


# --- 2/3 reconcile-level NOT_OBSERVED discipline -----------------------
def reconcile_case(rows_fn, attempts_fn):
    from gate2.measurement import reconcile_attempts
    return reconcile_attempts(seal_valid(), attempts_fn(), rows_fn())


def case_unavailable_not_zero():
    attempts = [attempt_record("attempt-1", "COMPLETED", "VALID"),
                attempt_record("attempt-2", "COMPLETED", "VALID"),
                attempt_record("attempt-3", "COMPLETED", "VALID")]
    rows = [observed_row("attempt-1", 5.0), not_observed_row("attempt-2", "index unreadable"),
            observed_row("attempt-3", 7.0)]
    acc = reconcile_case(lambda: rows, lambda: attempts)
    acct = acc.metrics["query_latency"]
    return {
        "n": acct.summary.n,
        "min": acct.summary.minimum, "max": acct.summary.maximum, "mean": acct.summary.mean,
        "observed_count": acct.observed_count, "not_observed_count": acct.not_observed_count,
        "values_present": sorted(str(r.value) for r in acct.rows),
        "required_observations_complete": acc.required_observations_complete,
        "projection_required_complete": acc.accounting.required_observations_complete,
    }


def case_all_required_unobserved():
    attempts = [attempt_record("attempt-1", "COMPLETED", "VALID"),
                attempt_record("attempt-2", "COMPLETED", "VALID"),
                attempt_record("attempt-3", "OMITTED", "VALID")]
    rows = [not_observed_row("attempt-1", "index unreadable"),
            not_observed_row("attempt-2", "index unreadable"),
            not_observed_row("attempt-3", "run never started")]
    acc = reconcile_case(lambda: rows, lambda: attempts)
    return {
        "required_observations_complete": acc.required_observations_complete,
        "summary": (acc.metrics["query_latency"].summary.n,
                    acc.metrics["query_latency"].summary.mean),
        "rows_all_none_values": all(r.value is None for r in acc.metrics["query_latency"].rows),
    }


def case_whitespace_reason_through_reconcile():
    """An OMITTED attempt needs a 'reasoned' NOT_OBSERVED row: is '   ' a reason?"""
    attempts = [attempt_record("attempt-1", "OMITTED", "VALID"),
                attempt_record("attempt-2", "COMPLETED", "VALID"),
                attempt_record("attempt-3", "COMPLETED", "VALID")]
    rows = [not_observed_row("attempt-1", "   "),
            observed_row("attempt-2", 5.0), observed_row("attempt-3", 6.0)]
    acc = reconcile_case(lambda: rows, lambda: attempts)
    return {"accepted": True,
            "omitted_row_reason": repr(acc.metrics["query_latency"].rows[0].reason)}


record("2a reconcile: 1 OBSERVED + 1 NOT_OBSERVED mixed summary",
       "n=2, stats None, not_observed counted separately",
       f"{case_unavailable_not_zero()}", "HOLDS_review")
record("3a reconcile: required metric entirely NOT_OBSERVED",
       "required_observations_complete False, mean None",
       f"{case_all_required_unobserved()}", "HOLDS_review")
try:
    detail = case_whitespace_reason_through_reconcile()
    record("2b reconcile accepts whitespace-only NOT_OBSERVED reason for OMITTED attempt",
           "MeasurementError (a reason must be a real reason)",
           f"RETURNED {detail}", "DEFECT_whitespace_reason_authorizes_omission")
except BaseException as exc:  # noqa: BLE001
    record("2b reconcile accepts whitespace-only NOT_OBSERVED reason for OMITTED attempt",
           "MeasurementError", f"RAISED {type(exc).__name__}: {exc}", "HOLDS")

# --- required metric denominator vacuity --------------------------------
def required_metric_empty_denominator():
    """A REQUIRED metric whose denominator selector selects no attempt."""
    from gate2.measurement import reconcile_attempts
    payload = seal_valid_payload_with_denominator("completed-attempts")
    try:
        acc = reconcile_attempts(payload, [attempt_record("attempt-1", "OMITTED", "VALID"),
                                           attempt_record("attempt-2", "OMITTED", "VALID"),
                                           attempt_record("attempt-3", "OMITTED", "VALID")], [])
        return {"required_observations_complete": acc.required_observations_complete,
                "denominator_attempt_ids": acc.metrics["query_latency"].denominator_attempt_ids,
                "protocol_valid": acc.protocol_valid}
    except BaseException as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"


def seal_valid_payload_with_denominator(token):
    from gate2.contracts import _validate_preregistration_payload, SealedPreregistration
    from gate2.contracts import _payload_digest  # type: ignore[attr-defined]
    from harness import valid_payload
    base = valid_payload()
    base["metrics"][0]["denominator"] = token
    validated = _validate_preregistration_payload(base)
    return SealedPreregistration(validated, _payload_digest(validated))


record("3b required metric with empty denominator selector",
       "vacuously complete is documented/accepted (contract decision L-3)",
       f"{required_metric_empty_denominator()}", "HOLDS_documented_vacuity")

sys.exit(emit("p1_not_observed.py"))

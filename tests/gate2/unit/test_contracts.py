from dataclasses import FrozenInstanceError

import pytest

from gate2.contracts import (
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    Disposition,
    EvidenceClass,
    MetricObservation,
    MetricSummary,
    ProtocolValidity,
    Scope,
)


def test_evidence_class_availability_validity_and_disposition_namespaces_are_distinct():
    assert {member.value for member in EvidenceClass} == {
        "MEASURED",
        "MATCHED",
        "VISUALLY_OBSERVED",
        "AUDIO_OBSERVED",
        "EDITORIAL_INFERENCE",
    }
    assert "NOT_OBSERVED" in {member.value for member in Availability}
    assert "NOT_OBSERVED" not in {member.value for member in EvidenceClass}
    assert "NOT_OBSERVED" not in {member.value for member in Disposition}
    assert {member.value for member in ProtocolValidity} == {"VALID", "INVALID"}
    assert {member.value for member in Disposition} == {
        "INVALID_PROTOCOL",
        "PRECONDITION_UNMET",
        "INSUFFICIENT_EVIDENCE",
        "NO_DEFICIT_OBSERVED",
        "DEFICIT_REPRODUCED",
        "CLASSIFICATION_AMBIGUOUS",
        "NO_MECHANISM_MAPPED",
        "ELIGIBLE_FOR_LATER_EVALUATION",
    }
    attempt = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.COMPLETED, ProtocolValidity.VALID)
    assert attempt.terminal_state is AttemptTerminalState.COMPLETED
    assert attempt.validity is ProtocolValidity.VALID
    with pytest.raises(FrozenInstanceError):
        attempt.run_id = "changed"
    with pytest.raises((TypeError, ValueError)):
        AttemptRecord("", "attempt-2", "process-1", AttemptTerminalState.COMPLETED, ProtocolValidity.VALID)
    raw = (MetricObservation("latency", "ms", 4.0, "clock", "source-1", "run-1", "attempt-1", EvidenceClass.MEASURED),)
    summary = MetricSummary("latency", "ms", raw, 1, None, None, None)
    assert summary.raw_observations == raw and summary.n == 1
    assert (summary.minimum, summary.maximum, summary.mean) == (None, None, None)


def test_synthetic_scope_enum_has_no_archive_or_production_value():
    assert {member.value for member in Scope} == {"synthetic_local"}

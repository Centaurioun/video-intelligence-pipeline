from dataclasses import replace

import pytest

from gate1.accounting import (
    AttemptRecord,
    FrozenPopulation,
    UnitDisposition,
    account_units,
    freeze_population,
)
from gate1.errors import Gate1Error
from gate1.types import AttemptId, Disposition, ExecutionStatus, UnitId


def uid(value):
    return UnitId(value)


def row(value, disposition=Disposition.SUCCEEDED, *, attempts=None, reason=None):
    history = tuple(attempts or [AttemptRecord(AttemptId(f"attempt-{value}"), ExecutionStatus.SUCCEEDED)])
    return UnitDisposition(uid(value), disposition, history, history[-1].attempt_id, reason)


def test_every_planned_unit_has_one_terminal_disposition():
    population = freeze_population([uid("q1"), uid("q2")], [uid("i1"), uid("i2")])
    rows = [row("q1"), row("q2"), row("i1"), row("i2")]
    summary = account_units(population, rows)
    assert summary.planned_denominator == 4
    assert summary.succeeded == 4


def test_missing_duplicate_and_unplanned_unit_rejected():
    population = freeze_population([uid("u1"), uid("u2")], [])
    for rows in ([row("u1")], [row("u1"), row("u1"), row("u2")], [row("u1"), row("u2"), row("u3")]):
        with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
            account_units(population, rows)


def test_balanced_missing_plus_duplicate_is_rejected_before_count_conservation():
    population = freeze_population([uid("u1"), uid("u2")], [])
    with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
        account_units(population, [row("u1"), row("u1")])


def test_multiply_classified_unit_is_rejected():
    population = freeze_population([uid("u1")], [])
    with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
        account_units(population, [row("u1"), row("u1")])


def test_failed_attempt_does_not_leave_units_unaccounted():
    population = freeze_population([uid("u1"), uid("u2")], [])
    attempt = AttemptRecord(AttemptId("a1"), ExecutionStatus.FAILED, "timeout")
    with pytest.raises(Gate1Error, match="UNIT_DISPOSITION_BIJECTION"):
        account_units(population, [row("u1", Disposition.FAILED, attempts=[attempt], reason="timeout")])


def test_retries_preserve_order_and_terminal_attempt_linkage():
    population = freeze_population([uid("u1")], [])
    history = (
        AttemptRecord(AttemptId("a1"), ExecutionStatus.FAILED, "transient"),
        AttemptRecord(AttemptId("a2"), ExecutionStatus.SUCCEEDED),
    )
    terminal = UnitDisposition(uid("u1"), Disposition.SUCCEEDED, history, AttemptId("a2"))
    assert account_units(population, [terminal]).attempts == 2
    with pytest.raises(Gate1Error, match="TERMINAL_ATTEMPT"):
        account_units(population, [replace(terminal, terminal_attempt_id=AttemptId("a1"))])


def test_failure_does_not_shrink_frozen_denominator():
    population = freeze_population([uid("u1"), uid("u2")], [])
    failed = row("u2", Disposition.FAILED, attempts=[AttemptRecord(AttemptId("a2"), ExecutionStatus.FAILED, "error")], reason="error")
    summary = account_units(population, [row("u1"), failed])
    assert summary.planned_denominator == 2
    assert summary.succeeded == 1 and summary.failed == 1


def test_omitted_is_not_measured_zero():
    population = freeze_population([uid("u1")], [])
    omitted = row("u1", Disposition.OMITTED, attempts=[AttemptRecord(AttemptId("a1"), ExecutionStatus.NOT_RUN, "not scheduled")], reason="not scheduled")
    summary = account_units(population, [omitted])
    assert summary.omitted == 1
    assert summary.measured_values == ()


def test_quarantined_is_not_ordinary_omission():
    population = freeze_population([uid("u1")], [])
    quarantined = row("u1", Disposition.QUARANTINED, attempts=[AttemptRecord(AttemptId("a1"), ExecutionStatus.BLOCKED, "protocol invalid")], reason="protocol invalid")
    summary = account_units(population, [quarantined])
    assert summary.quarantined == 1 and summary.omitted == 0


def test_quality_and_operational_denominators_are_distinct():
    queries = [uid(f"q{i}") for i in range(4)]
    slots = [uid(f"invocation-{i}") for i in range(8)]
    population = freeze_population(queries, slots)
    rows = [row(str(unit)) for unit in population.ids]
    summary = account_units(population, rows)
    assert population.quality_denominator == summary.quality_denominator == 4
    assert population.operational_denominator == summary.operational_denominator == 8


def test_population_rejects_duplicate_or_overlapping_denominator_membership():
    with pytest.raises(Gate1Error):
        freeze_population([uid("same"), uid("same")], [])
    with pytest.raises(Gate1Error):
        freeze_population([uid("same")], [uid("same")])


def test_non_success_requires_reason_and_terminal_attempt_reason():
    population = freeze_population([uid("u1")], [])
    failed = UnitDisposition(uid("u1"), Disposition.FAILED, (AttemptRecord(AttemptId("a1"), ExecutionStatus.FAILED, "failed"),), AttemptId("a1"))
    with pytest.raises(Gate1Error, match="DISPOSITION_REASON"):
        account_units(population, [failed])


def test_tampered_frozen_population_digest_is_rejected():
    population = freeze_population([uid("q1")], [uid("i1")])
    tampered = replace(population, digest="0" * 64)
    with pytest.raises(Gate1Error, match="FROZEN_POPULATION"):
        account_units(tampered, [row("q1"), row("i1")])


def test_disposition_counts_conserve_frozen_population():
    population = freeze_population([uid("u1"), uid("u2"), uid("u3"), uid("u4")], [])
    rows = [
        row("u1"),
        row("u2", Disposition.FAILED, attempts=[AttemptRecord(AttemptId("a2"), ExecutionStatus.FAILED, "error")], reason="error"),
        row("u3", Disposition.OMITTED, attempts=[AttemptRecord(AttemptId("a3"), ExecutionStatus.NOT_RUN, "not planned")], reason="not planned"),
        row("u4", Disposition.QUARANTINED, attempts=[AttemptRecord(AttemptId("a4"), ExecutionStatus.BLOCKED, "protocol invalid")], reason="protocol invalid"),
    ]
    summary = account_units(population, rows)
    assert summary.succeeded + summary.failed + summary.omitted + summary.quarantined == summary.planned_denominator == 4

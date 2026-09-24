"""Frozen evaluation-unit population and explicit terminal accounting."""

from collections import Counter
from dataclasses import dataclass

from .canonical import sha256_hex
from .errors import ErrorCode, Gate1Error
from .types import AttemptId, Disposition, ExecutionStatus, UnitId


@dataclass(frozen=True, slots=True)
class AttemptRecord:
    """One ordered execution attempt; retries remain visible in the ledger."""

    attempt_id: AttemptId
    execution_status: ExecutionStatus
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class FrozenPopulation:
    """Immutable, separately typed quality and operational unit sets."""

    ids: tuple[UnitId, ...]
    digest: str
    quality_ids: tuple[UnitId, ...]
    operational_ids: tuple[UnitId, ...]
    quality_denominator: int
    operational_denominator: int


@dataclass(frozen=True, slots=True)
class UnitDisposition:
    """Exactly one final disposition for a frozen unit, linked to its last attempt."""

    unit_id: UnitId
    disposition: Disposition
    attempts: tuple[AttemptRecord, ...]
    terminal_attempt_id: AttemptId
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class AccountingSummary:
    """Conserved counts over the frozen population, never successful-only rows."""

    planned_denominator: int
    succeeded: int
    failed: int
    omitted: int
    quarantined: int
    quality_denominator: int
    operational_denominator: int
    attempts: int
    measured_values: tuple[object, ...]


def _invalid(marker: str, detail: str) -> Gate1Error:
    return Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, f"{marker}: {detail}")


def _unique_units(values, name: str) -> tuple[UnitId, ...]:
    units = tuple(values)
    if any(not isinstance(unit, UnitId) for unit in units):
        raise _invalid("POPULATION_ID", f"{name} must contain UnitId values")
    if len(set(units)) != len(units):
        raise _invalid("POPULATION_ID", f"{name} contains duplicate unit IDs")
    return tuple(sorted(units, key=lambda unit: unit.value))


def freeze_population(quality_ids, operational_ids) -> FrozenPopulation:
    """Freeze both denominator populations and bind their identities with a digest."""
    quality = _unique_units(quality_ids, "quality_ids")
    operational = _unique_units(operational_ids, "operational_ids")
    overlap = set(quality) & set(operational)
    if overlap:
        raise _invalid("POPULATION_MEMBERSHIP", "a unit cannot represent both query quality and invocation coverage")
    ids = tuple(sorted((*quality, *operational), key=lambda unit: unit.value))
    material = {
        "schema_version": "gate1.frozen_population.v1",
        "quality_unit_ids": [unit.value for unit in quality],
        "operational_unit_ids": [unit.value for unit in operational],
    }
    return FrozenPopulation(ids, sha256_hex(material), quality, operational, len(quality), len(operational))


def _validate_row(row: UnitDisposition) -> None:
    if not isinstance(row, UnitDisposition) or not isinstance(row.unit_id, UnitId):
        raise _invalid("UNIT_DISPOSITION", "each row must contain a typed unit ID")
    if not isinstance(row.disposition, Disposition):
        raise _invalid("UNIT_DISPOSITION", "disposition is outside the closed vocabulary")
    if not row.attempts:
        raise _invalid("TERMINAL_ATTEMPT", "each terminal disposition must retain at least one attempt")
    if any(not isinstance(attempt, AttemptRecord) for attempt in row.attempts):
        raise _invalid("ATTEMPT_HISTORY", "attempt history contains an invalid row")
    attempt_ids = [attempt.attempt_id for attempt in row.attempts]
    if len(set(attempt_ids)) != len(attempt_ids):
        raise _invalid("ATTEMPT_HISTORY", "attempt IDs must be unique within a unit")
    if row.terminal_attempt_id != row.attempts[-1].attempt_id:
        raise _invalid("TERMINAL_ATTEMPT", "terminal reference must identify the last ordered attempt")
    for attempt in row.attempts:
        if not isinstance(attempt.execution_status, ExecutionStatus):
            raise _invalid("ATTEMPT_HISTORY", "execution status is outside the closed vocabulary")
        if attempt.execution_status == ExecutionStatus.FAILED and not attempt.reason:
            raise _invalid("ATTEMPT_REASON", "failed attempts require an explicit reason")
    terminal_status = row.attempts[-1].execution_status
    allowed_terminal = {
        Disposition.SUCCEEDED: {ExecutionStatus.SUCCEEDED},
        Disposition.FAILED: {ExecutionStatus.FAILED},
        Disposition.OMITTED: {ExecutionStatus.NOT_RUN},
        Disposition.QUARANTINED: {ExecutionStatus.BLOCKED, ExecutionStatus.FAILED},
    }
    if terminal_status not in allowed_terminal[row.disposition]:
        raise _invalid("DISPOSITION_STATUS", "terminal attempt status conflicts with unit disposition")
    if row.disposition != Disposition.SUCCEEDED and not row.reason:
        raise _invalid("DISPOSITION_REASON", "non-success dispositions require an explicit reason")


def account_units(planned: FrozenPopulation, rows) -> AccountingSummary:
    """Validate a row-level bijection before deriving any aggregate counts."""
    if not isinstance(planned, FrozenPopulation):
        raise _invalid("FROZEN_POPULATION", "planned population must be frozen before accounting")
    population_ids = planned.ids
    expected_ids = tuple(sorted((*planned.quality_ids, *planned.operational_ids), key=lambda unit: unit.value))
    expected_digest = sha256_hex({
        "schema_version": "gate1.frozen_population.v1",
        "quality_unit_ids": [unit.value for unit in planned.quality_ids],
        "operational_unit_ids": [unit.value for unit in planned.operational_ids],
    })
    if (
        len(set(population_ids)) != len(population_ids)
        or population_ids != expected_ids
        or len(planned.quality_ids) != planned.quality_denominator
        or len(planned.operational_ids) != planned.operational_denominator
        or set(planned.quality_ids) & set(planned.operational_ids)
        or planned.digest != expected_digest
    ):
        raise _invalid("FROZEN_POPULATION", "frozen population memberships, denominators, or digest are inconsistent")
    dispositions = tuple(rows)
    for row in dispositions:
        _validate_row(row)
    row_counts = Counter(row.unit_id for row in dispositions)
    planned_counts = Counter(population_ids)
    # This row-wise equality precedes disposition arithmetic; aggregate counts cannot mask a missing/duplicate pair.
    if row_counts != planned_counts:
        raise _invalid("UNIT_DISPOSITION_BIJECTION", "every frozen unit must have exactly one terminal disposition")

    counts = Counter(row.disposition for row in dispositions)
    return AccountingSummary(
        planned_denominator=len(population_ids),
        succeeded=counts[Disposition.SUCCEEDED],
        failed=counts[Disposition.FAILED],
        omitted=counts[Disposition.OMITTED],
        quarantined=counts[Disposition.QUARANTINED],
        quality_denominator=planned.quality_denominator,
        operational_denominator=planned.operational_denominator,
        attempts=sum(len(row.attempts) for row in dispositions),
        measured_values=(),
    )

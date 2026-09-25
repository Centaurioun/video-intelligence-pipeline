"""Frozen evaluation-unit population and explicit terminal accounting."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from .canonical import sha256_hex
from .errors import ErrorCode, Gate1Error
from .types import AttemptId, Disposition, ExecutionStatus, UnitId

_POPULATION_SCHEMA_VERSION = "gate1.frozen_population.v1"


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
    planned_unit_ids: tuple[str, ...]


def _invalid(marker: str, detail: str) -> Gate1Error:
    return Gate1Error(ErrorCode(marker), detail)


def _unique_units(values, name: str) -> tuple[UnitId, ...]:
    units = tuple(values)
    if any(not isinstance(unit, UnitId) for unit in units):
        raise _invalid("POPULATION_ID", f"{name} must contain UnitId values")
    if len(set(units)) != len(units):
        raise _invalid("POPULATION_ID", f"{name} contains duplicate unit IDs")
    return tuple(sorted(units, key=lambda unit: unit.value))


def _population_material(quality: tuple[UnitId, ...], operational: tuple[UnitId, ...]) -> dict[str, object]:
    """The exact digest preimage for a frozen population; excludes the digest itself."""
    return {
        "schema_version": _POPULATION_SCHEMA_VERSION,
        "quality_unit_ids": [unit.value for unit in quality],
        "operational_unit_ids": [unit.value for unit in operational],
    }


def frozen_population_document(population: FrozenPopulation) -> dict[str, object]:
    """Project a frozen population into the closed ``frozen_population.v1`` document shape."""
    if not isinstance(population, FrozenPopulation):
        raise _invalid("FROZEN_POPULATION", "expected a FrozenPopulation")
    return {
        **_population_material(population.quality_ids, population.operational_ids),
        "digest": population.digest,
    }


def freeze_population(quality_ids, operational_ids) -> FrozenPopulation:
    """Freeze both denominator populations and bind their identities with a digest."""
    quality = _unique_units(quality_ids, "quality_ids")
    operational = _unique_units(operational_ids, "operational_ids")
    overlap = set(quality) & set(operational)
    if overlap:
        raise _invalid("POPULATION_MEMBERSHIP", "a unit cannot represent both query quality and invocation coverage")
    ids = tuple(sorted((*quality, *operational), key=lambda unit: unit.value))
    material = _population_material(quality, operational)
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
    # Attempt execution status and unit disposition are independent. A unit may fail its
    # preregistered quality rule on a successfully executed attempt, and a quarantine may
    # follow any execution outcome; only a SUCCEEDED disposition requires a successful attempt.
    allowed_terminal = {
        Disposition.SUCCEEDED: {ExecutionStatus.SUCCEEDED},
        Disposition.FAILED: {ExecutionStatus.SUCCEEDED, ExecutionStatus.FAILED},
        Disposition.OMITTED: {ExecutionStatus.NOT_RUN, ExecutionStatus.BLOCKED},
        Disposition.QUARANTINED: {
            ExecutionStatus.SUCCEEDED, ExecutionStatus.FAILED,
            ExecutionStatus.NOT_RUN, ExecutionStatus.BLOCKED,
        },
    }
    if terminal_status not in allowed_terminal[row.disposition]:
        raise _invalid("DISPOSITION_STATUS", "terminal attempt status conflicts with unit disposition")
    if row.disposition != Disposition.SUCCEEDED and not row.reason:
        raise _invalid("DISPOSITION_REASON", "non-success dispositions require an explicit reason")


def account_units(planned: FrozenPopulation, rows, measured=None) -> AccountingSummary:
    """Validate a row-level bijection before deriving any aggregate counts."""
    if not isinstance(planned, FrozenPopulation):
        raise _invalid("FROZEN_POPULATION", "planned population must be frozen before accounting")
    population_ids = planned.ids
    expected_ids = tuple(sorted((*planned.quality_ids, *planned.operational_ids), key=lambda unit: unit.value))
    expected_digest = sha256_hex(_population_material(planned.quality_ids, planned.operational_ids))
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
    measured_map = _validated_measured(measured, dispositions)
    return AccountingSummary(
        planned_denominator=len(population_ids),
        succeeded=counts[Disposition.SUCCEEDED],
        failed=counts[Disposition.FAILED],
        omitted=counts[Disposition.OMITTED],
        quarantined=counts[Disposition.QUARANTINED],
        quality_denominator=planned.quality_denominator,
        operational_denominator=planned.operational_denominator,
        attempts=sum(len(row.attempts) for row in dispositions),
        measured_values=tuple(measured_map[unit] for unit in sorted(measured_map, key=lambda unit: unit.value)),
        planned_unit_ids=tuple(str(unit) for unit in population_ids),
    )


def _validated_measured(measured, dispositions) -> dict[UnitId, object]:
    """Accept measured values only for successfully accounted units.

    An omitted or quarantined unit must never be recoded as a measured zero, so a
    measured value supplied for a non-successful unit is a protocol defect.
    """
    if measured is None:
        return {}
    if not isinstance(measured, Mapping):
        raise _invalid("MEASURED_UNIT", "measured must map unit IDs to values")
    for unit_id in measured:
        if not isinstance(unit_id, UnitId):
            raise _invalid("MEASURED_UNIT", "measured keys must be typed unit IDs")
    by_unit = {row.unit_id: row for row in dispositions}
    for unit_id in measured:
        row = by_unit.get(unit_id)
        if row is None:
            raise _invalid("MEASURED_UNIT", f"{unit_id}: not part of the frozen population")
        if row.disposition != Disposition.SUCCEEDED:
            raise _invalid("MEASURED_NOT_SUCCESSFUL", f"{unit_id}: {row.disposition.value} cannot carry a measured value")
    return dict(measured)

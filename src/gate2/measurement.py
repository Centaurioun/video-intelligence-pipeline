"""Attempt, measurement, omission, and denominator accounting for Gate-2.

This module is the Task-3 accounting surface for local synthetic reliability
runs.  It consumes the frozen Task-1 records (``AttemptRecord``,
``MetricObservation``, ``MetricSummary``, ``Availability``,
``AttemptTerminalState``, ``ProtocolValidity``) and the sealed Task-2
preregistration, and it produces conserved counts plus per-metric summaries.

Two accounting axes are kept strictly separate:

* **terminal state** -- ``COMPLETED``/``FAILED``/``OMITTED``/``EXCLUDED`` -- is
  the attempt-outcome axis; every preregistered attempt ID appears exactly once.
* **protocol validity** -- ``VALID``/``INVALID`` -- is an orthogonal axis.  An
  invalid attempt is never dropped; it is retained in the raw population and
  merely kept out of the valid-only summary inputs.

Availability is a third, row-level axis: ``NOT_OBSERVED`` is never a zero, never
an evidence class, and never a terminal state.  A single observation is a single
observation: descriptive ``min``/``max``/``mean`` appear only when at least two
*observed* values exist, and nothing here computes an inferential statistic,
distribution, failure rate, or proportion.

Local result types (Task-3 scope)
--------------------------------

The Task-1 ``AccountingSummary`` historically carried only expected/observed
attempt IDs plus completed/failed/omitted/excluded counts, while Task 3
additionally owes valid/invalid counts, a derivation-bearing per-metric summary,
and denominators.  Decision D-L-1 widened ``AccountingSummary`` ADDITIVELY, so
the Task-3-local records below still carry the full accounting and the frozen
interchange projection is now truthful rather than thin:

* :class:`MetricAccounting` -- one preregistered metric's denominator, retained
  rows, observed/``NOT_OBSERVED`` counts, and its frozen ``MetricSummary``.
* :class:`MeasurementAccounting` -- the full attempt/measurement accounting.  It
  exposes the widened ``AccountingSummary`` through the
  :attr:`~MeasurementAccounting.accounting` property and the frozen
  ``MetricSummary`` mapping through
  :attr:`~MeasurementAccounting.metric_summaries`.

Every widened ``AccountingSummary`` field is DERIVED from the retained records
by the properties on :class:`MeasurementAccounting`; none of them is hardcoded.
Reaching the projection already implies the reconciliation conservation checks
held, because :func:`reconcile_attempts` fails closed on violation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, fields
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Dict, FrozenSet, Optional, Tuple, Union

from gate0.identity import opaque_id
from gate2.contracts import (
    AccountingSummary,
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    EvidenceClass,
    MetricObservation,
    MetricSummary,
    ProtocolValidity,
    SealedPreregistration,
)

RUN_TERMINAL_STATE = "NOT_STARTED"
"""Run-level sentinel terminal marker.  A run sentinel is not an attempt."""

RUN_SENTINEL_RECORD_ID = "run_sentinel"
"""The pinned literal ``record_id`` of the run-level ``RUN`` sentinel row.

``gate0.canonical_json.canonical_jsonl`` requires every JSONL row to be a Mapping
with a unique ascending string ``record_id``.  The blueprint pins the run-level
sentinel's identity to this literal; it is not derived from any run/attempt
identity because the sentinel names a run that never started an attempt.
"""

OBSERVATION_RECORD_ID_KIND = "observation"
"""Opaque-identifier kind of a measurement observation row's canonical ``record_id``."""

ASSERTION_REQUIRED_ENVELOPE_FIELDS = (
    "subject_id", "predicate", "value_type", "producer", "producer_ref",
    "input_coverage", "uncertainty", "assertion_status",
)
"""Canonical assertion envelope fields a Task-3 assertion row must carry."""


class MeasurementError(ValueError):
    """Invalid synthetic measurement row or measurement input."""


class AccountingError(MeasurementError):
    """Attempt, metric-cell, or denominator conservation failure."""


class MeasurementRecordKind(str, Enum):
    """Closed discriminator for the measurement record union."""

    RUN = "RUN"
    ATTEMPT = "ATTEMPT"
    OBSERVATION = "OBSERVATION"


def _require_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MeasurementError(f"{label} must be a nonempty string")
    return value


def _coerce_kind(value: Any) -> MeasurementRecordKind:
    if isinstance(value, MeasurementRecordKind):
        return value
    try:
        return MeasurementRecordKind(value)
    except ValueError as error:
        raise MeasurementError("unknown measurement record kind") from error


@dataclass(frozen=True)
class RunSentinelRecord:
    """Run-level ``RUN``/``NOT_STARTED`` record with a null ``attempt_id``.

    Prescribed serialized keys: ``record_kind`` (``"RUN"``), ``run_id``,
    ``status`` (``"NOT_STARTED"``), ``attempt_id`` (``null``), and a required
    nonempty ``reason`` naming why the run never started an attempt.  ``status``
    is its own closed slot, separate from the attempt terminal-state enum, which
    never gains ``NOT_STARTED``.

    This is deliberately *not* an :class:`~gate2.contracts.AttemptRecord` and it
    cannot be coerced into one: it names a run that never started an attempt, so
    it carries no attempt identity and is never counted in attempt accounting.
    """

    run_id: str
    reason: str
    status: str = RUN_TERMINAL_STATE
    record_kind: MeasurementRecordKind = MeasurementRecordKind.RUN
    attempt_id: None = None

    def __post_init__(self) -> None:
        _require_text(self.run_id, "run ID")
        _require_text(self.reason, "run sentinel reason")
        object.__setattr__(self, "record_kind", _coerce_kind(self.record_kind))
        if self.record_kind is not MeasurementRecordKind.RUN:
            raise MeasurementError("run sentinel must carry the RUN discriminator")
        if self.status != RUN_TERMINAL_STATE:
            raise MeasurementError("run sentinel status is NOT_STARTED only")
        if self.attempt_id is not None:
            raise MeasurementError("run sentinel has a null attempt_id and cannot name an attempt")


@dataclass(frozen=True)
class AttemptMeasurementRecord:
    """``ATTEMPT`` variant wrapping one :class:`AttemptRecord`.

    The wrapped attempt must carry a preregistered, non-null attempt ID; the
    preregistration membership itself is rechecked by :func:`reconcile_attempts`.
    A run sentinel or an observation cannot be coerced into this variant.
    """

    attempt: AttemptRecord
    record_kind: MeasurementRecordKind = MeasurementRecordKind.ATTEMPT

    def __post_init__(self) -> None:
        if not isinstance(self.attempt, AttemptRecord):
            raise TypeError("ATTEMPT records wrap an AttemptRecord; run sentinels and observations cannot be coerced")
        object.__setattr__(self, "record_kind", _coerce_kind(self.record_kind))
        if self.record_kind is not MeasurementRecordKind.ATTEMPT:
            raise MeasurementError("attempt record must carry the ATTEMPT discriminator")
        _require_text(self.attempt.attempt_id, "preregistered attempt ID")

    @property
    def run_id(self) -> str:
        return self.attempt.run_id

    @property
    def attempt_id(self) -> str:
        return self.attempt.attempt_id


MeasurementRecord = Union[RunSentinelRecord, AttemptMeasurementRecord, MetricObservation]

_OBSERVATION_FIELD_NAMES = tuple(field.name for field in fields(MetricObservation))
_OBSERVATION_RECORD_FIELDS = frozenset({"record_id", "record_kind", *_OBSERVATION_FIELD_NAMES})
_RUN_SENTINEL_FIELDS = frozenset({"record_id", "record_kind", "run_id", "status", "attempt_id", "reason"})
_ATTEMPT_RECORD_FIELDS = frozenset({
    "record_id", "record_kind", "run_id", "attempt_id", "process_id", "terminal_state", "validity",
    "preregistration_id", "exclusion_reason",
})


def measurement_record_id(row: Any) -> str:
    """The pinned canonical ``record_id`` of one measurement record or JSONL row.

    Derivation is deterministic and derives from identity already carried by the
    row rather than duplicating state:

    * ``RUN`` -- the pinned literal :data:`RUN_SENTINEL_RECORD_ID`;
    * ``ATTEMPT`` -- exactly the attempt's ``attempt_id``;
    * ``OBSERVATION`` -- ``opaque_id("observation", [run_id, attempt_id, metric_id])``,
      i.e. the row's canonical cell identity.

    A typed record (:class:`RunSentinelRecord`,
    :class:`AttemptMeasurementRecord`, :class:`AttemptRecord`,
    :class:`MetricObservation`) and its serialized Mapping yield the same value.
    """
    if isinstance(row, RunSentinelRecord):
        return RUN_SENTINEL_RECORD_ID
    if isinstance(row, AttemptMeasurementRecord):
        return row.attempt.attempt_id
    if isinstance(row, AttemptRecord):
        return row.attempt_id
    if isinstance(row, MetricObservation):
        return opaque_id(OBSERVATION_RECORD_ID_KIND, list(row.identity))
    if isinstance(row, Mapping):
        kind = _coerce_kind(row.get("record_kind"))
        if kind is MeasurementRecordKind.RUN:
            return RUN_SENTINEL_RECORD_ID
        if kind is MeasurementRecordKind.ATTEMPT:
            return _require_text(row.get("attempt_id"), "preregistered attempt ID")
        return opaque_id(OBSERVATION_RECORD_ID_KIND, [
            _require_text(row.get("run_id"), "run ID"),
            _require_text(row.get("attempt_id"), "attempt ID"),
            _require_text(row.get("metric_id"), "metric ID"),
        ])
    raise MeasurementError("cannot derive a record_id from this measurement record")


def _require_pinned_record_id(row: Mapping[str, Any], expected: str) -> None:
    carried = row.get("record_id")
    if not isinstance(carried, str) or not carried.strip():
        raise MeasurementError("MEASUREMENT_RECORD_ID_REQUIRED: every measurement row carries a nonempty record_id")
    if carried != expected:
        raise MeasurementError(
            f"MEASUREMENT_RECORD_ID_MISMATCH: record_id {carried!r} is not the pinned identity {expected!r}"
        )


def _require_exact_fields(keys: set, expected: frozenset, kind: MeasurementRecordKind) -> None:
    if keys == expected:
        return
    missing = sorted(expected - keys)
    unknown = sorted(keys - expected)
    raise MeasurementError(
        f"{kind.value} record fields mismatch; missing={missing}, unknown={unknown}"
    )


def _as_tuple(value: Any, label: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, (str, bytes)) or not isinstance(value, (tuple, list)):
        raise MeasurementError(f"{label} must be a sequence of identifiers")
    return tuple(value)


def parse_measurement_record(payload: Mapping[str, Any]) -> MeasurementRecord:
    """Parse one strict-closed measurement record into its closed union variant.

    The ``record_kind`` discriminator selects exactly one variant; every variant
    rejects unknown fields, missing fields, and an unknown discriminator.  Every
    variant additionally carries the pinned canonical ``record_id`` -- the
    ``"run_sentinel"`` literal for ``RUN``, exactly the ``attempt_id`` for
    ``ATTEMPT``, and the opaque cell identity for ``OBSERVATION`` -- which is
    required and re-derived rather than trusted.  A ``RUN`` payload with a
    non-null ``attempt_id``, a missing/nonempty ``reason``, or a ``status`` other
    than ``NOT_STARTED`` is rejected rather than coerced.
    """
    if not isinstance(payload, Mapping):
        raise TypeError("measurement record payload must be a mapping")
    if "record_kind" not in payload:
        raise MeasurementError("measurement record requires an explicit record_kind discriminator")
    kind = _coerce_kind(payload["record_kind"])
    keys = set(payload)

    if kind is MeasurementRecordKind.RUN:
        _require_exact_fields(keys, _RUN_SENTINEL_FIELDS, kind)
        _require_pinned_record_id(payload, RUN_SENTINEL_RECORD_ID)
        return RunSentinelRecord(
            run_id=payload["run_id"],
            reason=payload["reason"],
            status=payload["status"],
            record_kind=kind,
            attempt_id=payload["attempt_id"],
        )

    if kind is MeasurementRecordKind.ATTEMPT:
        _require_exact_fields(keys, _ATTEMPT_RECORD_FIELDS, kind)
        try:
            attempt = AttemptRecord(
                payload["run_id"], payload["attempt_id"], payload["process_id"],
                AttemptTerminalState(payload["terminal_state"]),
                ProtocolValidity(payload["validity"]),
                payload["preregistration_id"], payload["exclusion_reason"],
            )
        except (TypeError, ValueError) as error:
            raise MeasurementError(str(error)) from error
        _require_pinned_record_id(payload, measurement_record_id(attempt))
        return AttemptMeasurementRecord(attempt=attempt, record_kind=kind)

    _require_exact_fields(keys, _OBSERVATION_RECORD_FIELDS, kind)
    try:
        values: Dict[str, Any] = {key: payload[key] for key in _OBSERVATION_FIELD_NAMES}
        values["availability"] = Availability(values["availability"])
        values["evidence_class"] = (
            None if values["evidence_class"] is None else EvidenceClass(values["evidence_class"])
        )
        for name in ("input_refs", "review_refs", "retention_refs"):
            values[name] = _as_tuple(values[name], name)
        observation = MetricObservation(**values)
    except (TypeError, ValueError) as error:
        raise MeasurementError(str(error)) from error
    _require_pinned_record_id(payload, measurement_record_id(observation))
    return observation


def validate_measurement_rows(rows: Any) -> Tuple[MeasurementRecord, ...]:
    """Parse and validate one whole JSONL measurement population, fail-closed.

    Every row must be a Mapping carrying a canonical ``record_id``: a row without
    one is refused, a row whose ``record_id`` is not its pinned derived identity
    is refused, a duplicate ``record_id`` is refused, and the ``record_id``
    sequence must be strictly ascending -- exactly the row contract
    ``gate0.canonical_json.canonical_jsonl`` enforces at serialization time.
    """
    if isinstance(rows, (str, bytes)) or not isinstance(rows, (tuple, list)):
        raise MeasurementError("a measurement row population must be a sequence of rows")
    parsed = []
    seen: set = set()
    previous: Optional[str] = None
    for row in rows:
        record = parse_measurement_record(row)
        record_id = measurement_record_id(record)
        if record_id in seen:
            raise MeasurementError(
                f"DUPLICATE_RECORD_ID: measurement rows must be unique in record_id, saw {record_id!r} twice"
            )
        if previous is not None and record_id <= previous:
            raise MeasurementError(
                "MEASUREMENT_ROWS_NOT_ASCENDING: measurement rows must be ordered by record_id"
            )
        seen.add(record_id)
        previous = record_id
        parsed.append(record)
    return tuple(parsed)


def validate_measurement_row(
    row: MetricObservation,
    preregistration: SealedPreregistration,
    attempt: AttemptRecord,
) -> None:
    """Validate one raw metric row against its preregistration and attempt identity.

    Enforced here: the row's run/attempt identity must be the retained attempt's
    identity, the metric must be preregistered, and the row's unit, derivation,
    and source digest must match the preregistered metric and fixture digests.
    Assertion rows must additionally carry the canonical envelope fields.
    """
    if not isinstance(row, MetricObservation):
        raise TypeError("row must be MetricObservation")
    if not isinstance(preregistration, SealedPreregistration):
        raise TypeError("preregistration must be SealedPreregistration")
    if not isinstance(attempt, AttemptRecord):
        raise TypeError("attempt must be AttemptRecord")
    if (row.run_id, row.attempt_id) != (attempt.run_id, attempt.attempt_id):
        raise MeasurementError("metric row identity does not match the retained attempt")
    payload = preregistration.payload
    spec = next(
        (metric for metric in payload["metrics"] if metric["metric_id"] == row.metric_id), None
    )
    if spec is None:
        raise MeasurementError("metric row references an unpreregistered metric")
    if row.unit != spec["unit"]:
        raise MeasurementError("metric row unit drifts from the preregistered unit")
    if row.derivation != spec["derivation"]:
        raise MeasurementError("metric row derivation drifts from the preregistered derivation")
    if row.source_digest not in set(payload["fixture_digests"].values()):
        raise MeasurementError("metric row source digest is not a preregistered fixture digest")
    if row.is_assertion:
        missing = [name for name in ASSERTION_REQUIRED_ENVELOPE_FIELDS if not getattr(row, name)]
        if row.evidence_class is None:
            missing.append("evidence_class")
        if not row.input_refs:
            missing.append("input_refs")
        if missing:
            raise MeasurementError(f"assertion row is missing canonical fields: {sorted(missing)}")
    return None


@dataclass(frozen=True)
class MetricAccounting:
    """One preregistered metric's denominator, retained rows, and frozen summary.

    ``rows`` retains *every* validated cell for the metric.  ``valid_rows`` is the
    valid-attempt subset that feeds ``summary``; ``invalid_rows`` retains the
    invalid-attempt cells that are deliberately excluded from the summary.
    ``observed_count``/``not_observed_count`` count ``valid_rows`` only, so
    ``n == len(valid_rows)`` while ``len(rows) >= len(valid_rows)``.
    """

    metric_id: str
    unit: str
    derivation: str
    aggregation: str
    required: bool
    denominator: str
    denominator_attempt_ids: Tuple[str, ...]
    observed_attempt_ids: Tuple[str, ...]
    rows: Tuple[MetricObservation, ...]
    valid_rows: Tuple[MetricObservation, ...]
    invalid_rows: Tuple[MetricObservation, ...]
    observed_count: int
    not_observed_count: int
    summary: MetricSummary

    def __post_init__(self) -> None:
        _require_text(self.metric_id, "metric ID")
        _require_text(self.unit, "metric unit")
        _require_text(self.derivation, "metric derivation")
        _require_text(self.aggregation, "metric aggregation")
        _require_text(self.denominator, "metric denominator")
        for name in ("denominator_attempt_ids", "observed_attempt_ids", "rows",
                     "valid_rows", "invalid_rows"):
            if not isinstance(getattr(self, name), tuple):
                raise MeasurementError(f"{name} must be an immutable tuple")
        if len(set(self.denominator_attempt_ids)) != len(self.denominator_attempt_ids):
            raise MeasurementError("denominator attempt IDs must be unique")
        present = tuple(row.attempt_id for row in self.rows)
        if len(set(present)) != len(present):
            raise MeasurementError("metric accounting cannot contain duplicate cells")
        if present != self.observed_attempt_ids:
            raise MeasurementError("observed cell IDs must match the retained metric rows")
        if not set(self.observed_attempt_ids) <= set(self.denominator_attempt_ids):
            raise MeasurementError("metric cells must stay inside the preregistered denominator")
        if self.required and set(self.observed_attempt_ids) != set(self.denominator_attempt_ids):
            raise MeasurementError("a required metric must cover its preregistered denominator")
        if any(row.metric_id != self.metric_id or row.unit != self.unit for row in self.rows):
            raise MeasurementError("metric accounting rows must share metric ID and unit")
        if len(self.valid_rows) + len(self.invalid_rows) != len(self.rows):
            raise MeasurementError("valid/invalid rows must conserve the retained rows")
        if self.observed_count < 0 or self.not_observed_count < 0:
            raise MeasurementError("observed counts must be nonnegative")
        if self.observed_count + self.not_observed_count != len(self.valid_rows):
            raise MeasurementError("observed/not-observed counts must conserve valid rows")
        if self.summary.metric_id != self.metric_id or self.summary.unit != self.unit:
            raise MeasurementError("summary must match the metric accounting identity")
        if self.summary.n != len(self.valid_rows) or self.summary.raw_observations != self.valid_rows:
            raise MeasurementError("summary must retain exactly the valid-attempt rows")


@dataclass(frozen=True)
class MeasurementAccounting:
    """Conserved Task-3 attempt and measurement accounting.

    ``attempt_ids`` is the reconciled retained attempt population; it partitions
    the preregistered ``expected_attempt_ids`` exactly once.  ``valid_attempt_ids``
    and ``invalid_attempt_ids`` are membership sets partitioning that same
    population on the orthogonal validity axis (set-valued because membership,
    not order, is the meaning of the validity axis).  ``run_sentinels`` retains
    run-level records that are neither attempts nor counted as attempts.
    """

    preregistration_id: str
    expected_attempt_ids: Tuple[str, ...]
    attempt_ids: Tuple[str, ...]
    completed: int
    failed: int
    omitted: int
    excluded: int
    valid_attempt_ids: FrozenSet[str]
    invalid_attempt_ids: FrozenSet[str]
    attempt_records: Tuple[AttemptRecord, ...]
    run_sentinels: Tuple[RunSentinelRecord, ...]
    observations: Tuple[MetricObservation, ...]
    metrics: Mapping[str, MetricAccounting]

    def __post_init__(self) -> None:
        _require_text(self.preregistration_id, "preregistration ID")
        for name in ("expected_attempt_ids", "attempt_ids", "attempt_records",
                     "run_sentinels", "observations"):
            if not isinstance(getattr(self, name), tuple):
                raise MeasurementError(f"{name} must be an immutable tuple")
        for name in ("valid_attempt_ids", "invalid_attempt_ids"):
            if not isinstance(getattr(self, name), frozenset):
                raise MeasurementError(f"{name} must be a frozenset of attempt IDs")
        if len(set(self.expected_attempt_ids)) != len(self.expected_attempt_ids):
            raise MeasurementError("expected attempt IDs must be unique")
        if len(set(self.attempt_ids)) != len(self.attempt_ids):
            raise MeasurementError("retained attempt IDs must be unique")
        if set(self.attempt_ids) != set(self.expected_attempt_ids):
            raise MeasurementError("attempt terminal IDs must partition the preregistered population")
        if [record.attempt_id for record in self.attempt_records] != list(self.attempt_ids):
            raise MeasurementError("retained attempt records must match the retained attempt IDs")
        counts = (self.completed, self.failed, self.omitted, self.excluded)
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in counts):
            raise MeasurementError("terminal-state counts must be nonnegative integers")
        if sum(counts) != len(self.attempt_ids):
            raise MeasurementError("terminal-state counts must conserve the retained attempts")
        if self.valid_attempt_ids | self.invalid_attempt_ids != set(self.attempt_ids):
            raise MeasurementError("validity must partition the retained attempts")
        if self.valid_attempt_ids & self.invalid_attempt_ids:
            raise MeasurementError("an attempt cannot be both valid and invalid")
        if len(self.valid_attempt_ids) + len(self.invalid_attempt_ids) != len(self.attempt_ids):
            raise MeasurementError("valid/invalid attempt IDs must conserve the retained attempts")
        if any(not isinstance(value, str) or not value.strip() for value in self.valid_attempt_ids | self.invalid_attempt_ids):
            raise MeasurementError("validity partitions must contain nonempty attempt IDs")
        if not isinstance(self.metrics, Mapping) or not self.metrics:
            raise MeasurementError("metric accounting must cover the preregistered metrics")
        for key, value in self.metrics.items():
            if not isinstance(key, str) or not isinstance(value, MetricAccounting):
                raise MeasurementError("metric accounting must map metric IDs to MetricAccounting")
            if value.metric_id != key:
                raise MeasurementError("metric accounting key must match the metric ID")
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))

    @property
    def expected_count(self) -> int:
        return len(self.expected_attempt_ids)

    @property
    def observed_count(self) -> int:
        """Retained attempt records: the observed attempt population."""
        return len(self.attempt_ids)

    @property
    def attempted_count(self) -> int:
        """Attempts whose process actually reached a terminal execution state."""
        return self.completed + self.failed

    @property
    def valid_count(self) -> int:
        return len(self.valid_attempt_ids)

    @property
    def invalid_count(self) -> int:
        return len(self.invalid_attempt_ids)

    @property
    def metric_summaries(self) -> Mapping[str, MetricSummary]:
        """Frozen ``MetricSummary`` per preregistered metric (derivation lives on ``metrics``)."""
        return MappingProxyType({key: value.summary for key, value in self.metrics.items()})

    @property
    def denominator_conserved(self) -> bool:
        """Re-derive the denominator/key-set conservation invariant (D-L-1).

        ``reconcile_attempts`` fails closed on every population, key-set, and
        denominator violation *before* this record exists, so reaching the
        projection means conservation held.  Rather than assert a literal, this
        re-verifies over the held records that every metric cell lies inside its
        preregistered denominator and that the observed cell IDs are exactly the
        retained rows.
        """
        return bool(self.metrics) and all(
            tuple(row.attempt_id for row in account.rows) == account.observed_attempt_ids
            and set(account.observed_attempt_ids) <= set(account.denominator_attempt_ids)
            for account in self.metrics.values()
        )

    @property
    def failure_accounting_preserved(self) -> bool:
        """Re-derive that every preregistered attempt is retained exactly once.

        The terminal-state counts -- including FAILED, OMITTED and EXCLUDED --
        are recomputed from the retained ``AttemptRecord`` population and must
        equal the stored counts, so no failure can silently disappear.
        """
        retained = tuple(record.attempt_id for record in self.attempt_records)
        derived = tuple(
            sum(1 for record in self.attempt_records if record.terminal_state is state)
            for state in (AttemptTerminalState.COMPLETED, AttemptTerminalState.FAILED,
                          AttemptTerminalState.OMITTED, AttemptTerminalState.EXCLUDED)
        )
        return (
            retained == self.attempt_ids
            and len(set(self.attempt_ids)) == len(self.attempt_ids)
            and set(self.attempt_ids) == set(self.expected_attempt_ids)
            and derived == (self.completed, self.failed, self.omitted, self.excluded)
        )

    @property
    def required_observations_complete(self) -> bool:
        """Re-derive that every REQUIRED metric population is complete (D-L-1).

        For every preregistered metric whose ``required`` flag is true, every
        protocol-VALID attempt inside that metric's preregistered denominator
        must carry a retained cell whose availability is OBSERVED.  A required
        cell that is NOT_OBSERVED is an honest omission, never a value and never
        a clean negative, and it makes this False.

        A required metric whose denominator selects NO attempt -- or whose
        valid-attempt intersection is empty -- has NO evidence at all, so it
        cannot be complete either: an empty population is a missing required
        observation, not a satisfied universal.  Only the ``zero required
        metrics`` case (every preregistered metric is optional) stays vacuously
        True, because there is no required population to complete.
        """
        for account in self.metrics.values():
            if not account.required:
                continue
            denominator_valid = self.valid_attempt_ids & set(account.denominator_attempt_ids)
            if not denominator_valid:
                return False
            observed_valid = {
                row.attempt_id for row in account.valid_rows
                if row.availability is Availability.OBSERVED
            }
            if not denominator_valid <= observed_valid:
                return False
        return True

    @property
    def protocol_valid(self) -> bool:
        """Whether the retained attempt population is protocol-valid (D-L-1).

        True only when there is at least one retained attempt, every retained
        attempt's ``validity`` is VALID, and the denominator conservation
        invariant holds.  An INVALID attempt is still retained and accounted for;
        it makes the run-level protocol claim False rather than being dropped.
        """
        return (
            bool(self.attempt_records)
            and all(record.validity is ProtocolValidity.VALID for record in self.attempt_records)
            and self.denominator_conserved
        )

    @property
    def accounting(self) -> AccountingSummary:
        """The frozen Task-1 ``AccountingSummary`` projected from these records.

        The widened D-L-1 fields are derived from the retained records -- never
        hardcoded True -- so an unsatisfied invariant projects its fail-closed
        value instead of a claim.
        """
        return AccountingSummary(
            self.expected_attempt_ids, self.attempt_ids,
            self.completed, self.failed, self.omitted, self.excluded,
            attempts=self.attempt_records,
            protocol_valid=self.protocol_valid,
            required_observations_complete=self.required_observations_complete,
            denominator_conserved=self.denominator_conserved,
            failure_accounting_preserved=self.failure_accounting_preserved,
            metric_summaries=self.metric_summaries,
        )


def _normalize_denominator(value: str) -> str:
    return " ".join(str(value).replace("-", " ").replace("_", " ").lower().split())


_DENOMINATOR_SELECTORS: Dict[str, Callable[[AttemptRecord], bool]] = {
    "all attempts": lambda record: True,
    "attempted attempts": lambda record: record.terminal_state in (
        AttemptTerminalState.COMPLETED, AttemptTerminalState.FAILED),
    "completed attempts": lambda record: record.terminal_state is AttemptTerminalState.COMPLETED,
    "valid attempts": lambda record: record.validity is ProtocolValidity.VALID,
}


def _denominator_attempt_ids(
    spec: Mapping[str, Any], ordered: Tuple[AttemptRecord, ...]
) -> Tuple[str, ...]:
    selector = _DENOMINATOR_SELECTORS.get(_normalize_denominator(spec["denominator"]))
    if selector is None:
        raise MeasurementError(f"unpreregistered denominator token: {spec['denominator']!r}")
    known = {record.attempt_id for record in ordered}
    exclusions = tuple(spec["exclusions"])
    unknown = sorted(attempt_id for attempt_id in set(exclusions) if attempt_id not in known)
    if unknown:
        raise AccountingError(f"metric exclusions must name preregistered attempts: {unknown}")
    return tuple(
        record.attempt_id for record in ordered
        if record.terminal_state is not AttemptTerminalState.EXCLUDED
        and record.attempt_id not in set(exclusions)
        and selector(record)
    )


def reconcile_attempts(
    preregistration: SealedPreregistration,
    attempts: Any,
    observations: Any,
) -> MeasurementAccounting:
    """Reconcile attempts, cells, omissions, and denominators against a preregistration.

    Fails closed on any population or key-set difference before computing a
    summary.  Invalid attempts are retained; omitted attempts need a reasoned
    ``NOT_OBSERVED`` row; a distribution needs at least two observed values.
    """
    if not isinstance(preregistration, SealedPreregistration):
        raise TypeError("preregistration must be SealedPreregistration")
    if not isinstance(attempts, (tuple, list)):
        raise TypeError("attempts must be a sequence of attempt or run-sentinel records")
    if not isinstance(observations, (tuple, list)):
        raise TypeError("observations must be a sequence of metric observations")

    payload = preregistration.payload
    expected_ids = tuple(payload["expected_attempt_ids"])
    expected_runs = tuple(payload["expected_run_ids"])
    specs = {metric["metric_id"]: metric for metric in payload["metrics"]}

    sentinels = []
    records = []
    for item in attempts:
        if isinstance(item, RunSentinelRecord):
            if item.run_id not in expected_runs:
                raise AccountingError("run sentinel name is not preregistered")
            sentinels.append(item)
        elif isinstance(item, AttemptMeasurementRecord):
            records.append(item.attempt)
        elif isinstance(item, AttemptRecord):
            records.append(item)
        else:
            raise TypeError("attempt population accepts only AttemptRecord, ATTEMPT, or RUN records")
    if len({sentinel.run_id for sentinel in sentinels}) != len(sentinels):
        raise AccountingError("duplicate run-level sentinel identity")

    identifiers = [record.attempt_id for record in records]
    if len(set(identifiers)) != len(identifiers):
        raise AccountingError("duplicate attempt identity in the attempt population")
    if not set(identifiers) <= set(expected_ids):
        raise AccountingError("attempt population does not match preregistration: unexpected attempt IDs")
    if set(identifiers) != set(expected_ids):
        raise AccountingError("attempt population does not match preregistration")

    by_id = {record.attempt_id: record for record in records}
    ordered = tuple(by_id[attempt_id] for attempt_id in expected_ids)
    for record in ordered:
        if record.run_id not in expected_runs:
            raise AccountingError("attempt run identity is not preregistered")
        if record.preregistration_id is not None and record.preregistration_id != payload["preregistration_id"]:
            raise AccountingError("attempt record binds a different preregistration")
        if record.terminal_state is AttemptTerminalState.EXCLUDED and not preregistration.authorizes_exclusion(record):
            raise AccountingError("only preregistered exclusions are allowed")

    rows: list = []
    seen = set()
    for row in observations:
        if not isinstance(row, MetricObservation):
            raise TypeError("measurement population accepts only MetricObservation rows")
        attempt = by_id.get(row.attempt_id)
        if attempt is None or attempt.run_id != row.run_id:
            raise AccountingError("metric row does not resolve to a retained attempt identity")
        if row.metric_id not in specs:
            raise AccountingError("metric row references an unpreregistered metric")
        if row.identity in seen:
            raise AccountingError("duplicate metric cell identity")
        seen.add(row.identity)
        validate_measurement_row(row, preregistration, attempt)
        rows.append(row)

    metrics: Dict[str, MetricAccounting] = {}
    for metric_id in (metric["metric_id"] for metric in payload["metrics"]):
        spec = specs[metric_id]
        denominator_ids = _denominator_attempt_ids(spec, ordered)
        denominator_set = set(denominator_ids)
        metric_rows = tuple(row for row in rows if row.metric_id == metric_id)
        present = tuple(row.attempt_id for row in metric_rows)
        outside = sorted(set(present) - denominator_set)
        if outside:
            raise AccountingError(f"metric cell outside the preregistered denominator: {outside}")

        cells = {row.attempt_id: row for row in metric_rows}
        for record in ordered:
            if record.attempt_id not in denominator_set:
                continue
            cell = cells.get(record.attempt_id)
            if record.terminal_state is AttemptTerminalState.OMITTED:
                if cell is None:
                    if spec["required"]:
                        raise AccountingError("omitted attempt requires a reasoned NOT_OBSERVED row")
                    continue
                if cell.availability is Availability.OBSERVED:
                    raise AccountingError("an omitted attempt cannot report an observed value")
        if spec["required"] and set(present) != denominator_set:
            raise AccountingError("required metric cell missing from the preregistered denominator")

        valid_rows = tuple(
            row for row in metric_rows if by_id[row.attempt_id].validity is ProtocolValidity.VALID
        )
        invalid_rows = tuple(
            row for row in metric_rows if by_id[row.attempt_id].validity is ProtocolValidity.INVALID
        )
        observed_values = [
            row.value for row in valid_rows if row.availability is Availability.OBSERVED
        ]
        if len(observed_values) >= 2:
            statistics: Tuple[Optional[float], Optional[float], Optional[float]] = (
                min(observed_values), max(observed_values), sum(observed_values) / len(observed_values),
            )
        else:
            statistics = (None, None, None)
        summary = MetricSummary(metric_id, spec["unit"], valid_rows, len(valid_rows), *statistics)
        metrics[metric_id] = MetricAccounting(
            metric_id=metric_id,
            unit=spec["unit"],
            derivation=spec["derivation"],
            aggregation=spec["aggregation"],
            required=bool(spec["required"]),
            denominator=spec["denominator"],
            denominator_attempt_ids=denominator_ids,
            observed_attempt_ids=present,
            rows=metric_rows,
            valid_rows=valid_rows,
            invalid_rows=invalid_rows,
            observed_count=sum(
                1 for row in valid_rows if row.availability is Availability.OBSERVED
            ),
            not_observed_count=sum(
                1 for row in valid_rows if row.availability is Availability.NOT_OBSERVED
            ),
            summary=summary,
        )

    def _ids(predicate: Callable[[AttemptRecord], bool]) -> FrozenSet[str]:
        return frozenset(record.attempt_id for record in ordered if predicate(record))

    return MeasurementAccounting(
        preregistration_id=payload["preregistration_id"],
        expected_attempt_ids=expected_ids,
        attempt_ids=expected_ids,
        completed=sum(1 for record in ordered if record.terminal_state is AttemptTerminalState.COMPLETED),
        failed=sum(1 for record in ordered if record.terminal_state is AttemptTerminalState.FAILED),
        omitted=sum(1 for record in ordered if record.terminal_state is AttemptTerminalState.OMITTED),
        excluded=sum(1 for record in ordered if record.terminal_state is AttemptTerminalState.EXCLUDED),
        valid_attempt_ids=_ids(lambda record: record.validity is ProtocolValidity.VALID),
        invalid_attempt_ids=_ids(lambda record: record.validity is ProtocolValidity.INVALID),
        attempt_records=ordered,
        run_sentinels=tuple(sentinels),
        observations=tuple(rows),
        metrics=metrics,
    )


__all__ = [
    "ASSERTION_REQUIRED_ENVELOPE_FIELDS",
    "AccountingError",
    "AttemptMeasurementRecord",
    "MeasurementAccounting",
    "MeasurementError",
    "MeasurementRecord",
    "MeasurementRecordKind",
    "MetricAccounting",
    "OBSERVATION_RECORD_ID_KIND",
    "RUN_SENTINEL_RECORD_ID",
    "RUN_TERMINAL_STATE",
    "RunSentinelRecord",
    "measurement_record_id",
    "parse_measurement_record",
    "reconcile_attempts",
    "validate_measurement_row",
    "validate_measurement_rows",
]

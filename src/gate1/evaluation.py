"""Downstream metrics and validity/outcome recomputation.

Outcome is derived only after validity, from the frozen estimand and the
preregistered decision rule. A caller-supplied aggregate status, free-text
conclusion, winner language, or promotion decision is never accepted or emitted.
"""

from dataclasses import dataclass
from typing import Any, Mapping

from .accounting import AccountingSummary
from .canonical import sha256_hex
from .errors import ErrorCode, Gate1Error
from .ranking import SealedRankingArtifact
from .types import ExecutionStatus, Outcome, Validity

_SCHEMA_VERSION = "gate1.evaluation_report.v1"
_UNBOUND_LABEL_VERSION = "NOT_BOUND"
_OUTCOME_CONCLUSION = {
    Outcome.PASS: "the preregistered decision rule was met",
    Outcome.FAIL: "the preregistered decision rule was not met",
    Outcome.NO_CONCLUSION: "no benchmark outcome conclusion is available",
}


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(code), detail)


@dataclass(frozen=True, slots=True)
class MetricRules:
    """The frozen, preregistered estimand decision rule."""

    metric_name: str
    threshold: float
    comparison: str
    failure_rule: str

    def __post_init__(self) -> None:
        if not isinstance(self.metric_name, str) or not self.metric_name.strip():
            _fail("INVALID_METRIC_RULES", "metric_name")
        if isinstance(self.threshold, bool) or not isinstance(self.threshold, (int, float)):
            _fail("INVALID_METRIC_RULES", "threshold")
        if self.comparison not in (">=", "<="):
            _fail("INVALID_METRIC_RULES", "comparison")
        if not isinstance(self.failure_rule, str) or not self.failure_rule.strip():
            _fail("INVALID_METRIC_RULES", "failure_rule")


@dataclass(frozen=True, slots=True)
class FrozenLabels:
    """Downstream-only frozen label values, one per planned evaluation unit."""

    unit_ids: tuple[str, ...]
    values: Mapping[str, float]
    label_version: str

    def __post_init__(self) -> None:
        if not isinstance(self.label_version, str) or not self.label_version.strip():
            _fail("INVALID_LABELS", "label_version")
        if not isinstance(self.unit_ids, tuple) or not self.unit_ids:
            _fail("INVALID_LABELS", "unit_ids must be a non-empty tuple")
        if len(set(self.unit_ids)) != len(self.unit_ids):
            _fail("INVALID_LABELS", "unit_ids must be unique")
        if not isinstance(self.values, Mapping) or set(self.values) != set(self.unit_ids):
            _fail("INVALID_LABELS", "values must cover exactly the declared units")
        normalized: dict[str, float] = {}
        for unit in sorted(self.values):
            value = self.values[unit]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                _fail("INVALID_LABELS", f"label for {unit} must be numeric")
            normalized[unit] = float(value)
        object.__setattr__(self, "unit_ids", tuple(sorted(self.unit_ids)))
        object.__setattr__(self, "values", normalized)


@dataclass(frozen=True, slots=True)
class EvaluationReport:
    """A deterministic projection of recomputed execution, validity, and outcome."""

    execution_status: str
    validity: str
    outcome: str
    metric_name: str
    metric_value: float
    threshold: float
    comparison: str
    accounted_units: int
    label_version: str
    conclusion: str
    digest: str

    def to_canonical_projection(self) -> dict[str, Any]:
        """Project into the closed ``evaluation_report.v1`` document shape."""
        return {
            "schema_version": _SCHEMA_VERSION,
            "execution_status": self.execution_status,
            "validity": self.validity,
            "outcome": self.outcome,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
            "comparison": self.comparison,
            "accounted_units": self.accounted_units,
            "label_version": self.label_version,
            "conclusion": self.conclusion,
            "digest": self.digest,
        }


def _metric_value(rules: MetricRules, metrics: Mapping[str, float]) -> float:
    if not isinstance(metrics, Mapping) or rules.metric_name not in metrics:
        _fail("MISSING_METRIC", rules.metric_name)
    value = metrics[rules.metric_name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail("INVALID_METRIC_VALUE", rules.metric_name)
    return float(value)


def _meets(rules: MetricRules, value: float) -> bool:
    return value >= rules.threshold if rules.comparison == ">=" else value <= rules.threshold


def recompute_outcome(
    execution_status: ExecutionStatus | str,
    validity: Validity | str,
    rules: MetricRules,
    metrics: Mapping[str, float],
    *,
    accounted_units: int = 0,
    label_version: str = _UNBOUND_LABEL_VERSION,
) -> EvaluationReport:
    """Derive the outcome from the frozen closed state matrix; never from caller text."""
    try:
        execution = ExecutionStatus(execution_status)
    except (ValueError, TypeError):
        _fail("INVALID_EXECUTION_STATUS", repr(execution_status))
    try:
        valid = Validity(validity)
    except (ValueError, TypeError):
        _fail("INVALID_VALIDITY", repr(validity))
    if valid is Validity.UNKNOWN:
        _fail("UNKNOWN_VALIDITY", "unknown validity cannot yield an outcome")
    if not isinstance(rules, MetricRules):
        _fail("INVALID_METRIC_RULES", "expected MetricRules")
    value = _metric_value(rules, metrics)
    if valid is Validity.INVALID_PROTOCOL:
        outcome = Outcome.NO_CONCLUSION
    elif execution in (ExecutionStatus.NOT_RUN, ExecutionStatus.BLOCKED):
        outcome = Outcome.NO_CONCLUSION
    elif execution is ExecutionStatus.FAILED:
        # A fully accounted miss is admissible negative evidence and can never become a PASS.
        outcome = Outcome.FAIL
    else:
        outcome = Outcome.PASS if _meets(rules, value) else Outcome.FAIL
    document = {
        "schema_version": _SCHEMA_VERSION,
        "execution_status": execution.value,
        "validity": valid.value,
        "outcome": outcome.value,
        "metric_name": rules.metric_name,
        "metric_value": value,
        "threshold": float(rules.threshold),
        "comparison": rules.comparison,
        "accounted_units": int(accounted_units),
        "label_version": label_version,
    }
    return EvaluationReport(
        execution_status=execution.value,
        validity=valid.value,
        outcome=outcome.value,
        metric_name=rules.metric_name,
        metric_value=value,
        threshold=float(rules.threshold),
        comparison=rules.comparison,
        accounted_units=int(accounted_units),
        label_version=label_version,
        conclusion=_OUTCOME_CONCLUSION[outcome],
        digest=sha256_hex(document),
    )


def evaluate(
    ranking: SealedRankingArtifact,
    labels: FrozenLabels,
    rules: MetricRules,
    accounting: AccountingSummary,
    execution_status: ExecutionStatus | str,
) -> EvaluationReport:
    """Recompute the metric over the frozen unit set and derive validity then outcome."""
    if not isinstance(ranking, SealedRankingArtifact):
        _fail("INVALID_RANKING_ARTIFACT", "expected a sealed ranking artifact")
    if not isinstance(labels, FrozenLabels):
        _fail("INVALID_LABELS", "expected FrozenLabels")
    if not isinstance(rules, MetricRules):
        _fail("INVALID_METRIC_RULES", "expected MetricRules")
    if not isinstance(accounting, AccountingSummary):
        _fail("INVALID_ACCOUNTING", "expected AccountingSummary")
    # Metrics always use the frozen denominator; labels may not shrink it.
    if len(labels.unit_ids) != accounting.planned_denominator:
        _fail("FROZEN_DENOMINATOR_MISMATCH", "downstream labels must cover the frozen planned population")
    # Cardinality alone is not the frozen denominator: a disjoint unit set of equal size
    # must fail too (spec section 8: metrics use the frozen denominator).
    if set(labels.unit_ids) != {str(unit) for unit in accounting.planned_unit_ids}:
        _fail("FROZEN_DENOMINATOR_MISMATCH", "downstream labels must name exactly the frozen planned units")
    values = [labels.values[unit] for unit in labels.unit_ids]
    metric_value = sum(values) / len(values)
    # A quarantine is protocol invalidation, not an ordinary quality miss.
    validity = Validity.INVALID_PROTOCOL if accounting.quarantined else Validity.VALID
    return recompute_outcome(
        execution_status,
        validity,
        rules,
        {rules.metric_name: metric_value},
        accounted_units=accounting.planned_denominator,
        label_version=labels.label_version,
    )

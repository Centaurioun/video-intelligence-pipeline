"""Typed, deterministic measurement records for Gate 2 evidence capture."""
from __future__ import annotations

import re
import statistics
import math
from fractions import Fraction
from dataclasses import dataclass, field
from typing import Any

from gate0.identity import digest_json

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})
_DECISION_LABEL = re.compile(r"(?<![A-Z0-9])(?:BR-[A-Z0-9_-]+|C[1-7]|T[1-9])(?![A-Z0-9])", re.IGNORECASE)


class _NotObserved:
    __slots__ = ()

    def __repr__(self) -> str:
        return "NOT_OBSERVED"

    def __bool__(self) -> bool:
        return False


NOT_OBSERVED = _NotObserved()


def _is_decision_label(value: Any) -> bool:
    return isinstance(value, str) and _DECISION_LABEL.search(value) is not None


@dataclass(frozen=True)
class Measurement:
    metric_id: str
    unit: str
    value: Any
    evidence_class: str | None
    derivation: str
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.metric_id, str) or not self.metric_id.strip():
            raise ValueError("a measurement requires a descriptive metric identity")
        object.__setattr__(self, "metric_id", self.metric_id.strip())
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("a measurement requires a unit")
        if not isinstance(self.derivation, str) or not self.derivation.strip():
            raise ValueError("a measurement requires a stated derivation")
        if self.value is NOT_OBSERVED:
            if self.unit != "n/a" or self.derivation != "not measured":
                raise ValueError("a NOT_OBSERVED value requires canonical unit and derivation")
            if self.evidence_class is not None:
                raise ValueError("a NOT_OBSERVED value has no evidence class")
            if not isinstance(self.reason, str) or not self.reason.strip():
                raise ValueError("a NOT_OBSERVED value requires a stated reason")
            if _is_decision_label(self.reason.strip()):
                raise ValueError("a decision label may not serve as a NOT_OBSERVED reason")
            return
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise ValueError("measurement values must be numeric or NOT_OBSERVED")
        if isinstance(self.value, float) and not math.isfinite(self.value):
            raise ValueError("measurement values must be finite")
        if self.evidence_class not in CANONICAL_EVIDENCE_CLASSES:
            raise ValueError(f"invalid evidence class: {self.evidence_class!r}")

    @classmethod
    def measured(cls, *, metric_id: str, value: Any, unit: str,
                 derivation: str, evidence_class: str = "MEASURED") -> "Measurement":
        if not isinstance(metric_id, str) or not metric_id.strip():
            raise ValueError("a measurement requires a descriptive metric identity")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError("a measurement requires a unit")
        if not isinstance(derivation, str) or not derivation.strip():
            raise ValueError("a measured value requires a stated derivation")
        if evidence_class not in CANONICAL_EVIDENCE_CLASSES:
            raise ValueError(f"invalid evidence class: {evidence_class!r}")
        if value is NOT_OBSERVED:
            raise ValueError("NOT_OBSERVED values use Measurement.not_observed")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("measurement values must be numeric")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("measurement values must be finite")
        if _is_decision_label(value):
            raise ValueError("a decision label may not stand in for a measurement")
        return cls(metric_id.strip(), unit.strip(), value, evidence_class, derivation.strip())

    @classmethod
    def not_observed(cls, *, metric_id: str, reason: str) -> "Measurement":
        if not isinstance(metric_id, str) or not metric_id.strip():
            raise ValueError("a NOT_OBSERVED value requires a descriptive metric identity")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("a NOT_OBSERVED value requires a stated reason")
        if _is_decision_label(reason.strip()):
            raise ValueError("a decision label may not serve as a NOT_OBSERVED reason")
        return cls(metric_id.strip(), "n/a", NOT_OBSERVED, None, "not measured", reason.strip())

    def to_dict(self) -> dict[str, Any]:
        result = {
            "metric_id": self.metric_id,
            "unit": self.unit,
            "value": None if self.value is NOT_OBSERVED else self.value,
            "derivation": self.derivation,
        }
        if self.value is NOT_OBSERVED:
            result["status"] = "NOT_OBSERVED"
            result["reason"] = self.reason
        else:
            result["evidence_class"] = self.evidence_class
        return result


@dataclass(init=False, frozen=True)
class MeasurementSet:
    _measurements: tuple[Measurement, ...] = field(default_factory=tuple, repr=False)

    def __init__(self, measurements: list[Measurement] | tuple[Measurement, ...] | None = None) -> None:
        object.__setattr__(self, "_measurements", tuple(measurements) if measurements is not None else ())

    @property
    def measurements(self) -> tuple[Measurement, ...]:
        """Return an immutable snapshot of the contained measurement records."""
        return self._measurements

    def add(self, measurement: Measurement) -> None:
        if not isinstance(measurement, Measurement):
            raise TypeError("measurement set accepts Measurement records only")
        object.__setattr__(self, "_measurements", (*self._measurements, measurement))

    def measured(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is not NOT_OBSERVED)

    def not_observed(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is NOT_OBSERVED)

    def summarize(self, metric_id: str) -> dict[str, Any]:
        """Summarize comparable measurements, or raise ValueError when unsafe."""
        values = [m.value for m in self.measured() if m.metric_id == metric_id]
        if not values:
            raise ValueError(f"no measured values for {metric_id}")
        try:
            ordered = sorted(values)
            if len(ordered) % 2:
                median = ordered[len(ordered) // 2]
            elif all(isinstance(value, int) for value in ordered):
                midpoint_sum = ordered[len(ordered) // 2 - 1] + ordered[len(ordered) // 2]
                median = midpoint_sum // 2 if midpoint_sum % 2 == 0 else Fraction(midpoint_sum, 2)
            else:
                median = statistics.median(ordered)
            minimum, maximum = min(ordered), max(ordered)
        except (TypeError, OverflowError) as exc:
            raise ValueError("summary requires finite, mutually comparable values") from exc
        return {
            "metric_id": metric_id,
            "n": len(values),
            "min": minimum,
            "median": median,
            "max": maximum,
            "is_distribution": len(values) >= 2,
        }

    def to_dict(self) -> dict[str, Any]:
        document = {
            "schema_version": "gate2.measurement.v1",
            "measured": [m.to_dict() for m in self.measured()],
            "not_observed": [m.to_dict() for m in self.not_observed()],
        }
        document["measurement_set_digest"] = digest_json(document)
        return document

"""Gate-2 measurement capture.

A decision label is never a measurement, and NOT_OBSERVED is never an evidence
class.  A single sample is never a result.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Any

from gate0.identity import digest_json

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

_DECISION_PREFIXES = ("BR-", "C1", "C2", "C3", "C4", "C5", "C6", "C7",
                      "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9")


class _NotObserved:
    def __repr__(self) -> str:  # pragma: no cover - representation only
        return "NOT_OBSERVED"

    def __bool__(self) -> bool:
        return False


NOT_OBSERVED = _NotObserved()


@dataclass(frozen=True)
class Measurement:
    metric_id: str
    unit: str
    value: Any
    evidence_class: str | None
    derivation: str
    reason: str | None = None

    @classmethod
    def measured(cls, *, metric_id: str, value: Any, unit: str, derivation: str,
                 evidence_class: str = "MEASURED") -> "Measurement":
        if not derivation:
            raise ValueError("a measured value requires a stated derivation")
        if evidence_class not in CANONICAL_EVIDENCE_CLASSES:
            raise ValueError(f"invalid evidence class: {evidence_class!r}")
        if value is NOT_OBSERVED:
            raise ValueError("NOT_OBSERVED values use Measurement.not_observed")
        return cls(metric_id, unit, value, evidence_class, derivation, None)

    @classmethod
    def not_observed(cls, *, metric_id: str, reason: str) -> "Measurement":
        if not reason:
            raise ValueError("a NOT_OBSERVED value requires a stated reason")
        if any(token in reason.upper() for token in _DECISION_PREFIXES):
            raise ValueError("a decision label may not stand in for a measurement")
        return cls(metric_id, "n/a", NOT_OBSERVED, None, "not measured", reason)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "unit": self.unit,
            "value": None if self.value is NOT_OBSERVED else self.value,
            "evidence_class": self.evidence_class,
            "derivation": self.derivation,
            "reason": self.reason,
        }


@dataclass
class MeasurementSet:
    measurements: list[Measurement] = field(default_factory=list)

    def add(self, measurement: Measurement) -> None:
        self.measurements.append(measurement)

    def measured(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is not NOT_OBSERVED)

    def not_observed(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is NOT_OBSERVED)

    def summarize(self, metric_id: str) -> dict[str, Any]:
        values = [m.value for m in self.measured() if m.metric_id == metric_id]
        if not values:
            raise ValueError(f"no measured values for {metric_id}")
        return {
            "metric_id": metric_id,
            "n": len(values),
            "min": min(values),
            "median": statistics.median(values),
            "max": max(values),
            "is_distribution": len(values) >= 2,
        }

    def to_dict(self) -> dict[str, Any]:
        document = {
            "measured": [m.to_dict() for m in self.measured()],
            "not_observed": [m.to_dict() for m in self.not_observed()],
        }
        document["measurement_set_digest"] = digest_json(document)
        return document

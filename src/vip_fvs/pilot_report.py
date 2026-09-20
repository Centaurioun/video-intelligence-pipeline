"""Versioned quality/performance reporting for the local semantic pilot.

This module is deliberately a data-contract boundary.  It does not execute or
import the FVS pipeline, run models, or make production claims.  A report may
carry measured observations from a synthetic/local run, while unavailable
observations remain explicit ``NOT_OBSERVED`` records with a JSON ``null``
value.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from numbers import Real
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "vip_fvs.pilot_report.v1"
EVIDENCE_CLASSES = (
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
)
NOT_OBSERVED = "NOT_OBSERVED"
SYNTHETIC_SCOPE = "LOCAL_SYNTHETIC_ONLY"
DEFAULT_NON_CLAIMS = (
    "real-media quality",
    "archive-wide quality or coverage",
    "production latency, throughput, or capacity",
    "provider/cloud inference behavior",
    "frame-accurate editorial suitability",
)


class PilotReportError(ValueError):
    """Raised when a report violates the versioned pilot contract."""


def _check_text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PilotReportError(f"{name} must be a non-empty string")
    return value.strip()


def _check_evidence(value: Any) -> str:
    value = _check_text("evidence_class", value)
    if value not in EVIDENCE_CLASSES:
        raise PilotReportError(f"unsupported evidence class: {value}")
    return value


def _check_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int, float)):
        if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
            raise PilotReportError("metric value must be finite")
        return value
    raise PilotReportError("metric value must be JSON scalar or null")


@dataclass(frozen=True)
class Observation:
    """One quality/performance observation with assertion-level provenance."""

    metric_id: str
    value: Any
    unit: str | None
    evidence_class: str
    status: str = "OBSERVED"
    note: str | None = None

    def __post_init__(self) -> None:
        _check_text("metric_id", self.metric_id)
        _check_evidence(self.evidence_class)
        if self.status not in {"OBSERVED", NOT_OBSERVED}:
            raise PilotReportError("status must be OBSERVED or NOT_OBSERVED")
        if self.status == NOT_OBSERVED and self.value is not None:
            raise PilotReportError("NOT_OBSERVED observations must have a null value")
        if self.status == "OBSERVED" and self.value is None:
            raise PilotReportError("OBSERVED observations must have a value")
        _check_value(self.value)
        if self.unit is not None:
            _check_text("unit", self.unit)
        if self.note is not None:
            _check_text("note", self.note)

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "metric_id": self.metric_id,
            "value": self.value,
            "unit": self.unit,
            "evidence_class": self.evidence_class,
            "status": self.status,
        }
        if self.note is not None:
            result["note"] = self.note
        return result


def observation(metric_id: str, value: Any = None, *, unit: str | None = None,
                evidence_class: str = "MEASURED", status: str | None = None,
                note: str | None = None) -> Observation:
    """Construct an observation, inferring ``NOT_OBSERVED`` only from null.

    Callers can still explicitly pass a non-null value with ``NOT_OBSERVED``;
    validation rejects that combination rather than silently changing it.
    """
    effective_status = NOT_OBSERVED if value is None else (status or "OBSERVED")
    return Observation(metric_id, value, unit, evidence_class, effective_status, note)


def _observations(values: Mapping[str, Any] | Sequence[Observation] | None) -> tuple[Observation, ...]:
    if values is None:
        return ()
    if isinstance(values, Mapping):
        result = []
        for key, value in values.items():
            if isinstance(value, Observation):
                if value.metric_id != str(key):
                    raise PilotReportError("mapping key does not match observation metric_id")
                result.append(value)
            elif isinstance(value, Mapping):
                result.append(observation(str(key), value.get("value"),
                    unit=value.get("unit"), evidence_class=value.get("evidence_class", "MEASURED"),
                    status=value.get("status"), note=value.get("note")))
            else:
                result.append(observation(str(key), value))
        return tuple(sorted(result, key=lambda item: item.metric_id))
    result = tuple(values)
    if any(not isinstance(item, Observation) for item in result):
        raise PilotReportError("observations must be Observation values")
    ids = [item.metric_id for item in result]
    if len(ids) != len(set(ids)):
        raise PilotReportError("metric_id values must be unique")
    return tuple(sorted(result, key=lambda item: item.metric_id))


@dataclass(frozen=True)
class PilotReport:
    report_id: str
    run_id: str
    scope: str
    quality: tuple[Observation, ...]
    performance: tuple[Observation, ...]
    non_claims: tuple[str, ...]
    NOT_OBSERVED: tuple[str, ...]
    export_eligible: bool = False
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        _check_text("report_id", self.report_id)
        _check_text("run_id", self.run_id)
        if self.schema_version != SCHEMA_VERSION:
            raise PilotReportError("unsupported pilot report schema version")
        if self.scope != SYNTHETIC_SCOPE:
            raise PilotReportError("pilot reports are restricted to LOCAL_SYNTHETIC_ONLY")
        if self.export_eligible is not False:
            raise PilotReportError("synthetic pilot reports are never export eligible")
        for item in (*self.quality, *self.performance):
            if not isinstance(item, Observation):
                raise PilotReportError("report observations must be typed")
        if not self.non_claims or any(not isinstance(item, str) or not item.strip() for item in self.non_claims):
            raise PilotReportError("synthetic reports require explicit non-claims")
        if any(not isinstance(item, str) or not item.strip() for item in self.NOT_OBSERVED):
            raise PilotReportError("NOT_OBSERVED entries must be non-empty strings")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "report_id": self.report_id,
            "run_id": self.run_id,
            "scope": self.scope,
            "quality": [item.to_dict() for item in self.quality],
            "performance": [item.to_dict() for item in self.performance],
            "non_claims": list(self.non_claims),
            "NOT_OBSERVED": list(self.NOT_OBSERVED),
            "export_eligible": False,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":")) + "\n"


def build_pilot_report(*, run_id: str, quality: Mapping[str, Any] | Sequence[Observation] | None = None,
                       performance: Mapping[str, Any] | Sequence[Observation] | None = None,
                       report_id: str | None = None, non_claims: Sequence[str] = DEFAULT_NON_CLAIMS,
                       not_observed: Sequence[str] = ()) -> PilotReport:
    """Build a deterministic, synthetic-only report without touching FVS runtime."""
    run_id = _check_text("run_id", run_id)
    quality_rows = _observations(quality)
    performance_rows = _observations(performance)
    if report_id is None:
        digest = hashlib.sha256((run_id + "\0" + json.dumps(
            {"quality": [x.to_dict() for x in quality_rows],
             "performance": [x.to_dict() for x in performance_rows]},
            sort_keys=True, separators=(",", ":"))).encode()).hexdigest()[:16]
        report_id = f"pilot-report-{digest}"
    return PilotReport(_check_text("report_id", report_id), run_id, SYNTHETIC_SCOPE,
                       quality_rows, performance_rows, tuple(non_claims), tuple(not_observed))


__all__ = ["EVIDENCE_CLASSES", "NOT_OBSERVED", "Observation", "PilotReport",
           "PilotReportError", "SCHEMA_VERSION", "SYNTHETIC_SCOPE", "build_pilot_report",
           "observation"]

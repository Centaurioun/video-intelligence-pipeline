"""Stage C loader telemetry, run-budget snapshot, and resource-ceiling validators."""
from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from ._pilot_execution_io import (
    PilotAttemptError,
    _canonical,
    _is_finite_number,
    _mapping_matches,
    _read_checkpoint_json,
    _valid_digest,
)

_STAGE_C_TELEMETRY_KEYS = frozenset({
    "model_loads", "image_inputs", "video_inputs", "text_inputs", "is_test_double",
    "terminal_stopped", "stop_reason", "operations", "resource_snapshots",
    "peak_rss_bytes", "peak_mps_driver_bytes",
})
_STAGE_C_NONNEG_INT_KEYS = ("image_inputs", "video_inputs", "text_inputs", "peak_rss_bytes")
_RESOURCE_SNAPSHOT_KEYS = frozenset({
    "elapsed_seconds", "peak_rss_bytes", "mps_allocated_bytes", "mps_driver_bytes", "temp_bytes",
})
_RESOURCE_SNAPSHOT_NONNEG_KEYS = ("peak_rss_bytes", "mps_driver_bytes", "temp_bytes")
_BUDGET_SNAPSHOT_KEYS = frozenset({
    "authority_id", "authority_sha256", "limits", "query_invocations", "asset_count",
    "window_count", "elapsed_seconds", "refusal_count", "refusal_reasons", "terminal", "stop_reason",
})
_SORTED_RESOURCE_CEILING_KEYS = (
    "max_encoded_inputs", "max_model_loads", "max_mps_driver_bytes",
    "max_rss_bytes", "max_temp_bytes", "max_wall_clock_seconds",
)
_RESOURCE_CEILING_KEY_SET = frozenset(_SORTED_RESOURCE_CEILING_KEYS)


def _is_nonneg_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _is_pos_int(value: object) -> bool:
    return type(value) is int and value > 0


def _is_optional_nonneg_int(value: object) -> bool:
    return value is None or _is_nonneg_int(value)


def _is_nonempty_list(value: object) -> bool:
    return type(value) is list and bool(value)


def _is_nonneg_finite(value: object) -> bool:
    return _is_finite_number(value) and float(value) >= 0  # type: ignore[arg-type]


def _stage_c_header_valid(value: Mapping[str, object]) -> bool:
    expected_flags = {
        "model_loads": 1, "is_test_double": False, "terminal_stopped": False, "stop_reason": None,
    }
    if set(value) != _STAGE_C_TELEMETRY_KEYS or not _mapping_matches(value, expected_flags):
        return False
    if not all(_is_nonneg_int(value.get(k)) for k in _STAGE_C_NONNEG_INT_KEYS):
        return False
    if not _is_optional_nonneg_int(value.get("peak_mps_driver_bytes")):
        return False
    return _is_nonempty_list(value.get("operations")) and _is_nonempty_list(value.get("resource_snapshots"))


def _is_valid_resource_snapshot(sample: object) -> bool:
    if type(sample) is not dict or set(sample) != _RESOURCE_SNAPSHOT_KEYS:
        return False
    if not all(_is_nonneg_int(sample.get(k)) for k in _RESOURCE_SNAPSHOT_NONNEG_KEYS):
        return False
    return _is_optional_nonneg_int(sample.get("mps_allocated_bytes")) and _is_nonneg_finite(sample.get("elapsed_seconds"))


def _is_valid_operation_item(item: object) -> bool:
    if type(item) is not dict or set(item) != {"operation", "unit_count"}:
        return False
    return type(item["operation"]) is str and _is_pos_int(item["unit_count"])


def _operation_totals_match(value: Mapping[str, Any], operations: list[dict[str, Any]]) -> bool:
    for name in ("text", "image", "video"):
        total = sum(item["unit_count"] for item in operations if item["operation"] == name)
        if total != value[f"{name}_inputs"]:
            return False
    return True


def _require_stage_c_snapshots(snapshots: list[Any]) -> None:
    if not all(_is_valid_resource_snapshot(sample) for sample in snapshots):
        raise PilotAttemptError("STAGE_C_RESOURCE_OBSERVATION_INVALID")


def _require_stage_c_operations(value: Mapping[str, Any]) -> None:
    operations: list[dict[str, Any]] = value["operations"]
    if not all(_is_valid_operation_item(item) for item in operations):
        raise PilotAttemptError("STAGE_C_OPERATION_LEDGER_INVALID")
    if not _operation_totals_match(value, operations):
        raise PilotAttemptError("STAGE_C_OPERATION_LEDGER_MISMATCH")


def _validate_stage_c_telemetry(value: Mapping[str, object]) -> dict[str, object]:
    if not _stage_c_header_valid(value):
        raise PilotAttemptError("STAGE_C_TELEMETRY_NOT_SUCCESSFUL_BUILD")
    _require_stage_c_snapshots(value["resource_snapshots"])  # type: ignore[arg-type]
    _require_stage_c_operations(value)
    return json.loads(_canonical(value))


def read_stage_c_telemetry(path: str | Path) -> Mapping[str, object]:
    """Read existing loader telemetry and validate its closed sampled evidence shape."""
    return MappingProxyType(_validate_stage_c_telemetry(_read_checkpoint_json(Path(path))))


def _is_valid_limits_dict(limits: object) -> bool:
    if type(limits) is not dict or not limits:
        return False
    return all(_is_pos_int(v) for v in limits.values())


def _is_valid_refusal_reasons(reasons: object) -> bool:
    return type(reasons) in (list, tuple) and all(type(item) is str for item in reasons)  # type: ignore[union-attr]


def _budget_header_valid(value: Mapping[str, object]) -> bool:
    if set(value) != _BUDGET_SNAPSHOT_KEYS:
        return False
    auth_id = value.get("authority_id")
    if type(auth_id) is not str or not auth_id:
        return False
    return _valid_digest(value.get("authority_sha256")) and _is_valid_limits_dict(value.get("limits"))


def _budget_metrics_valid(value: Mapping[str, object]) -> bool:
    if not all(_is_nonneg_int(value.get(k)) for k in ("query_invocations", "asset_count", "refusal_count")):
        return False
    if not _is_pos_int(value.get("window_count")) or not _is_nonneg_finite(value.get("elapsed_seconds")):
        return False
    if not _is_valid_refusal_reasons(value.get("refusal_reasons")) or type(value.get("terminal")) is not bool:
        return False
    stop_reason = value.get("stop_reason")
    return stop_reason is None or type(stop_reason) is str


def _validate_completed_build_budget(value: Mapping[str, object]) -> dict[str, object]:
    if not _budget_header_valid(value) or not _budget_metrics_valid(value):
        raise PilotAttemptError("PILOT_BUILD_BUDGET_SNAPSHOT_INVALID")
    return json.loads(_canonical(value))


def _budgets_monotonic(start: Mapping[str, Any], end: Mapping[str, Any]) -> bool:
    fixed = ("authority_id", "authority_sha256", "limits", "asset_count", "window_count")
    if not all(end[k] == start[k] for k in fixed):
        return False
    if any(end[k] < start[k] for k in ("query_invocations", "refusal_count", "elapsed_seconds")):
        return False
    return (not start["terminal"]) or bool(end["terminal"])


def _terminal_budget_extends(initial: Mapping[str, object], final: Mapping[str, object]) -> bool:
    try:
        start = _validate_completed_build_budget(initial)
        end = _validate_completed_build_budget(final)
    except PilotAttemptError:
        return False
    return _budgets_monotonic(start, end)


def _parse_positive_resource_ceilings(value: Mapping[str, object]) -> dict[str, int]:
    if set(value) != _RESOURCE_CEILING_KEY_SET or not all(_is_pos_int(value.get(k)) for k in _SORTED_RESOURCE_CEILING_KEYS):
        raise PilotAttemptError("PILOT_BUILD_RESOURCE_CEILINGS_INVALID")
    return {key: int(value[key]) for key in _SORTED_RESOURCE_CEILING_KEYS}  # type: ignore[arg-type]


def _measure_telemetry_peaks(telemetry: Mapping[str, Any]) -> dict[str, int | float]:
    samples: list[dict[str, Any]] = telemetry["resource_snapshots"]
    encoded_total = int(telemetry["image_inputs"]) + int(telemetry["video_inputs"]) + int(telemetry["text_inputs"])
    return {
        "max_model_loads": telemetry["model_loads"],
        "max_encoded_inputs": encoded_total,
        "max_wall_clock_seconds": max(s["elapsed_seconds"] for s in samples),
        "max_rss_bytes": max(s["peak_rss_bytes"] for s in samples),
        "max_mps_driver_bytes": max(s["mps_driver_bytes"] for s in samples),
        "max_temp_bytes": max(s["temp_bytes"] for s in samples),
    }


def _validate_build_resource_ceilings(
    value: Mapping[str, object], telemetry: Mapping[str, object],
) -> dict[str, int]:
    ceilings = _parse_positive_resource_ceilings(value)
    measured = _measure_telemetry_peaks(telemetry)
    if any(measured[key] > ceilings[key] for key in _SORTED_RESOURCE_CEILING_KEYS):
        raise PilotAttemptError("PILOT_BUILD_RESOURCE_CEILING_EXCEEDED")
    return ceilings

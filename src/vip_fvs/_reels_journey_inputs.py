"""Input validation and temporal-window parsing helpers for the generated Reels journey."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
import math
from pathlib import Path
from typing import Any

from persistent_local_index import model_space


JOURNEY_INPUT_PIN_MISMATCH = "JOURNEY_INPUT_PIN_MISMATCH"
JOURNEY_STAGE_INVALID = "JOURNEY_STAGE_INVALID"
JOURNEY_UNATTESTED_SOURCE_REFUSED = "JOURNEY_UNATTESTED_SOURCE_REFUSED"

_TUPLE_ERROR = "near_duplicate_window_seconds tuple must be (int, positive int)"
_TYPE_ERROR = (
    "near_duplicate_window_seconds must be Fraction, (num, den), int, float, or str"
)


@dataclass(frozen=True)
class JourneyInputSpec:
    """Typed container for operator inputs to ``run_generated_reels_journey``."""

    query: str
    seed: int
    target_duration_seconds: int
    requested_variant_count: int
    near_duplicate_window_seconds: Fraction | tuple[int, int] | str | int | float | None = None
    stop_after_stage: str | None = None
    external_sources: Sequence[str | Path] | None = None


def _default_window_seconds() -> Fraction:
    return Fraction(str(model_space.SAMPLING_INTERVAL_SECONDS))


def _coerce_window_identity(value: Fraction, _refusal_cls: type[Exception]) -> Fraction:
    return value


def _coerce_window_int(value: int, _refusal_cls: type[Exception]) -> Fraction:
    return Fraction(value, 1)


def _coerce_window_float(value: float, refusal_cls: type[Exception]) -> Fraction:
    if not math.isfinite(value):
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be finite",
        )
    return Fraction(str(value))


def _parse_window_string(text: str, refusal_cls: type[Exception]) -> Fraction:
    try:
        return Fraction(text.strip())
    except (ValueError, ZeroDivisionError) as exc:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            f"near_duplicate_window_seconds is invalid: {text!r}",
        ) from exc


def _coerce_window_tuple(value: tuple[Any, ...], refusal_cls: type[Exception]) -> Fraction:
    if len(value) != 2:
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, _TYPE_ERROR)
    num, den = value
    _require_exact_int(num, _TUPLE_ERROR, refusal_cls)
    _require_int_at_least(den, 1, _TUPLE_ERROR, refusal_cls)
    return Fraction(num, den)


_WINDOW_COERCERS: dict[type[Any], Callable[[Any, type[Exception]], Fraction]] = {
    Fraction: _coerce_window_identity,
    int: _coerce_window_int,
    float: _coerce_window_float,
    str: _parse_window_string,
    tuple: _coerce_window_tuple,
}


def _coerce_window_fraction(
    value: Fraction | tuple[int, int] | str | int | float,
    refusal_cls: type[Exception],
) -> Fraction:
    coercer = _WINDOW_COERCERS.get(type(value))
    if coercer is None:
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, _TYPE_ERROR)
    return coercer(value, refusal_cls)


def resolve_near_duplicate_window_seconds(
    value: Fraction | tuple[int, int] | str | int | float | None,
    refusal_cls: type[Exception],
) -> Fraction:
    """Resolve and validate the non-negative rational temporal near-duplicate window."""
    resolved = (
        _default_window_seconds()
        if value is None
        else _coerce_window_fraction(value, refusal_cls)
    )
    if resolved < 0:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be non-negative",
        )
    return resolved


def _require_synthetic_only(
    external_sources: Sequence[str | Path] | None,
    refusal_cls: type[Exception],
) -> None:
    if external_sources:
        raise refusal_cls(
            JOURNEY_UNATTESTED_SOURCE_REFUSED,
            "arbitrary external source video files are refused; journey is generated/synthetic-only",
        )


def _require_valid_stage(
    stop_after_stage: str | None,
    valid_stages: tuple[str, ...],
    refusal_cls: type[Exception],
) -> None:
    if stop_after_stage is None:
        return
    if stop_after_stage not in valid_stages:
        raise refusal_cls(
            JOURNEY_STAGE_INVALID,
            f"stop_after_stage must be one of {valid_stages}",
        )


def _require_non_empty_query(query: Any, refusal_cls: type[Exception]) -> None:
    if not isinstance(query, str):
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, "query must be a non-empty string")
    if not query.strip():
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, "query must be a non-empty string")


def _require_exact_int(value: Any, message: str, refusal_cls: type[Exception]) -> None:
    if type(value) is not int:
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, message)


def _require_int_at_least(
    value: Any,
    minimum: int,
    message: str,
    refusal_cls: type[Exception],
) -> None:
    _require_exact_int(value, message, refusal_cls)
    if value < minimum:
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, message)


def _build_input_pins(spec: JourneyInputSpec, resolved_window: Fraction) -> dict[str, Any]:
    return {
        "query": spec.query.strip(),
        "seed": spec.seed,
        "target_duration_seconds": spec.target_duration_seconds,
        "requested_variant_count": spec.requested_variant_count,
        "near_duplicate_window_seconds": {
            "numerator": resolved_window.numerator,
            "denominator": resolved_window.denominator,
        },
        "synthetic_only": True,
    }


def validate_journey_inputs(
    spec: JourneyInputSpec,
    *,
    valid_stages: tuple[str, ...],
    refusal_cls: type[Exception],
) -> tuple[Fraction, dict[str, Any]]:
    """Validate journey inputs and build the canonical ``input_pins`` payload."""
    _require_synthetic_only(spec.external_sources, refusal_cls)
    _require_valid_stage(spec.stop_after_stage, valid_stages, refusal_cls)
    _require_non_empty_query(spec.query, refusal_cls)
    _require_exact_int(spec.seed, "seed must be an exact integer", refusal_cls)
    _require_int_at_least(
        spec.target_duration_seconds,
        1,
        "target_duration_seconds must be a positive integer",
        refusal_cls,
    )
    _require_int_at_least(
        spec.requested_variant_count,
        1,
        "requested_variant_count must be a positive integer",
        refusal_cls,
    )
    resolved_window = resolve_near_duplicate_window_seconds(
        spec.near_duplicate_window_seconds,
        refusal_cls,
    )
    return resolved_window, _build_input_pins(spec, resolved_window)

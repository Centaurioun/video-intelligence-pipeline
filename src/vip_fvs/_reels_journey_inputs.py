"""Input validation and temporal-window parsing helpers for the generated Reels journey."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
import math
from pathlib import Path
from typing import Any

from persistent_local_index import model_space


JOURNEY_INPUT_PIN_MISMATCH = "JOURNEY_INPUT_PIN_MISMATCH"
JOURNEY_STAGE_INVALID = "JOURNEY_STAGE_INVALID"
JOURNEY_UNATTESTED_SOURCE_REFUSED = "JOURNEY_UNATTESTED_SOURCE_REFUSED"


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


def _parse_window_string(text: str, refusal_cls: type[Exception]) -> Fraction:
    stripped = text.strip()
    if not stripped:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be a non-negative rational value",
        )
    try:
        return Fraction(stripped)
    except (ValueError, ZeroDivisionError) as exc:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            f"near_duplicate_window_seconds is invalid: {text!r}",
        ) from exc


def _coerce_window_tuple(value: tuple[Any, Any], refusal_cls: type[Exception]) -> Fraction:
    num, den = value
    if type(num) is not int or type(den) is not int:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds tuple must be (int, positive int)",
        )
    if den <= 0:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds tuple must be (int, positive int)",
        )
    return Fraction(num, den)


def _coerce_window_number(value: int | float, refusal_cls: type[Exception]) -> Fraction:
    if isinstance(value, int):
        return Fraction(value, 1)
    if not math.isfinite(value):
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be finite",
        )
    return Fraction(str(value))


def _coerce_window_structured(value: Any, refusal_cls: type[Exception]) -> Fraction:
    if isinstance(value, str):
        return _parse_window_string(value, refusal_cls)
    if isinstance(value, tuple) and len(value) == 2:
        return _coerce_window_tuple(value, refusal_cls)
    raise refusal_cls(
        JOURNEY_INPUT_PIN_MISMATCH,
        "near_duplicate_window_seconds must be Fraction, (num, den), int, float, or str",
    )


def _coerce_window_fraction(
    value: Fraction | tuple[int, int] | str | int | float,
    refusal_cls: type[Exception],
) -> Fraction:
    if isinstance(value, bool):
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must not be bool",
        )
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, float)):
        return _coerce_window_number(value, refusal_cls)
    return _coerce_window_structured(value, refusal_cls)


def resolve_near_duplicate_window_seconds(
    value: Fraction | tuple[int, int] | str | int | float | None,
    refusal_cls: type[Exception],
) -> Fraction:
    """Resolve and validate the non-negative rational temporal near-duplicate window."""
    if value is None:
        resolved = Fraction(str(model_space.SAMPLING_INTERVAL_SECONDS))
    else:
        resolved = _coerce_window_fraction(value, refusal_cls)
    if resolved < 0:
        raise refusal_cls(
            JOURNEY_INPUT_PIN_MISMATCH,
            "near_duplicate_window_seconds must be non-negative",
        )
    return resolved


def _validate_source_and_stage(
    spec: JourneyInputSpec,
    valid_stages: tuple[str, ...],
    refusal_cls: type[Exception],
) -> None:
    if spec.external_sources:
        raise refusal_cls(
            JOURNEY_UNATTESTED_SOURCE_REFUSED,
            "arbitrary external source video files are refused; journey is generated/synthetic-only",
        )
    if spec.stop_after_stage is not None and spec.stop_after_stage not in valid_stages:
        raise refusal_cls(
            JOURNEY_STAGE_INVALID,
            f"stop_after_stage must be one of {valid_stages}",
        )


def _require_non_empty_query(query: Any, refusal_cls: type[Exception]) -> None:
    if not isinstance(query, str) or not query.strip():
        raise refusal_cls(JOURNEY_INPUT_PIN_MISMATCH, "query must be a non-empty string")


def _require_exact_int(value: Any, message: str, refusal_cls: type[Exception]) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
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


def validate_journey_inputs(
    spec: JourneyInputSpec,
    *,
    valid_stages: tuple[str, ...],
    refusal_cls: type[Exception],
) -> tuple[Fraction, dict[str, Any]]:
    """Validate journey inputs and build the canonical ``input_pins`` payload."""
    _validate_source_and_stage(spec, valid_stages, refusal_cls)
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
    input_pins = {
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
    return resolved_window, input_pins

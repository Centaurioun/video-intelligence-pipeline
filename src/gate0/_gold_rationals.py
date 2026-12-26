"""Exact rational parsing helpers for Gate-0 interval evidence."""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Any, Mapping


def is_exact_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_positive(result: Fraction, field: str, positive: bool) -> Fraction:
    if positive and result <= 0:
        raise ValueError(f"{field} must be positive")
    return result


def _parse_pair(numerator: Any, denominator: Any, field: str) -> Fraction:
    if not (is_exact_int(numerator) and is_exact_int(denominator)):
        raise ValueError(f"{field} must be an exact rational number")
    if denominator <= 0:
        raise ValueError(f"{field} denominator must be positive")
    return Fraction(numerator, denominator)


def _parse_mapping(value: Mapping[str, Any], field: str) -> Fraction:
    if set(value) != {"numerator", "denominator"}:
        raise ValueError(f"{field} must be an exact rational object")
    return _parse_pair(value["numerator"], value["denominator"], field)


def _parse_sequence(value: tuple[Any, ...] | list[Any], field: str) -> Fraction:
    if len(value) != 2:
        raise ValueError(f"{field} must be an exact rational pair")
    return _parse_pair(value[0], value[1], field)


def _parse_numeric(value: Any, field: str) -> Fraction:
    if is_exact_int(value):
        return Fraction(value)
    if isinstance(value, float) and math.isfinite(value):
        return Fraction(value)
    raise ValueError(f"{field} must be an exact rational number")


def parse_exact_rational(
    value: Any, *, field: str, allow_numeric: bool = False, positive: bool = False
) -> Fraction:
    if isinstance(value, Mapping):
        result = _parse_mapping(value, field)
    elif isinstance(value, (tuple, list)):
        result = _parse_sequence(value, field)
    elif allow_numeric:
        result = _parse_numeric(value, field)
    else:
        raise ValueError(f"{field} must be an exact rational number")
    return _require_positive(result, field, positive)


def optional_rational(
    event: Mapping[str, Any], key: str, default: Fraction, *, positive: bool = False
) -> Fraction:
    raw = event.get(key)
    if raw is None:
        return default
    return parse_exact_rational(raw, field=f"gold {key}", positive=positive)

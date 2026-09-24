"""Deterministic in-memory synthetic arm fixtures.

This module performs declared data arithmetic over a closed specification. It does
not fetch, load, or resolve a model, provider, backend, or runtime: a provider-shaped
arm identifier stays opaque data and never becomes a resolved capability.
"""

from dataclasses import dataclass
from typing import Mapping

from .errors import ErrorCode, Gate1Error
from .ranking import RankingInput


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, f"{code}: {detail}".rstrip())


@dataclass(frozen=True, slots=True)
class SyntheticSpec:
    """A closed, deterministic synthetic fixture description."""

    comparison_id: str
    protocol_id: str
    arm_ids: tuple[str, ...]
    query_ids: tuple[str, ...]
    candidate_ids: tuple[str, ...]
    scores: Mapping[str, Mapping[str, Mapping[str, float]]]


def produce_synthetic_arms(spec: SyntheticSpec) -> tuple[RankingInput, ...]:
    """Project a synthetic specification into one frozen ranking input per arm."""
    if not isinstance(spec, SyntheticSpec):
        _fail("INVALID_SYNTHETIC_SPEC", "expected SyntheticSpec")
    if not isinstance(spec.arm_ids, tuple) or not spec.arm_ids:
        _fail("INVALID_SYNTHETIC_SPEC", "at least one arm is required")
    if len(set(spec.arm_ids)) != len(spec.arm_ids):
        _fail("INVALID_SYNTHETIC_SPEC", "arm identifiers must be unique")
    if not isinstance(spec.scores, Mapping) or set(spec.scores) != set(spec.arm_ids):
        _fail("INVALID_SYNTHETIC_SPEC", "fixture scores must cover exactly the declared arms")
    arms: list[RankingInput] = []
    for arm_id in spec.arm_ids:
        arms.append(RankingInput(
            comparison_id=spec.comparison_id,
            protocol_id=spec.protocol_id,
            arm_id=arm_id,
            query_ids=tuple(spec.query_ids),
            candidate_ids=tuple(spec.candidate_ids),
            scores={query: dict(row) for query, row in spec.scores[arm_id].items()},
        ))
    return tuple(arms)

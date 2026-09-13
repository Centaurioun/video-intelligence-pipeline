"""Offline synthetic embedding seam for Gate 1.

This module intentionally has no provider, network, model-loading, or
vector-service path. It fabricates no runtime, provider, or resource evidence.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from gate1.contracts.types import (
    SYNTHETIC_BACKEND,
    BenchmarkEnvelope,
    EmbeddingPayload,
    EmbeddingRecord,
)

MISSING_VECTOR_REASON = "MISSING_FAKE_VECTOR"
SYNTHETIC_ABSENCE_REASON = "SYNTHETIC_INLINE_VECTOR"


class EmbeddingError(ValueError):
    """Raised when a synthetic embedding request is not admissible."""


class FakeEmbeddingAdapter:
    """Deterministic local embedding seam backed by an in-memory vector table.

    `provider_calls` exists to make the zero-egress property directly
    assertable; there is no code path that could increment it.
    """

    def __init__(self, vectors: Mapping[tuple[str, str], Sequence[float]]) -> None:
        self._vectors = {key: tuple(float(value) for value in vector)
                         for key, vector in vectors.items()}
        self.provider_calls = 0

    def _lookup(self, arm_id: str, key: str) -> tuple[float, ...] | None:
        return self._vectors.get((arm_id, key))

    def embed(
        self,
        arm_id: str,
        space_id: str,
        kind: str,
        key: str,
        *,
        envelope: BenchmarkEnvelope,
    ) -> EmbeddingRecord:
        """Produce one operation record for `arm_id`/`key` under `envelope`."""
        if envelope.arm_id != arm_id:
            raise EmbeddingError(
                f"envelope arm {envelope.arm_id!r} does not match requested arm {arm_id!r}"
            )
        if envelope.resolved_backend != SYNTHETIC_BACKEND:
            raise EmbeddingError(
                "synthetic embedding envelopes may not claim an observed backend"
            )
        if kind not in {"query", "candidate"}:
            raise EmbeddingError(f"unsupported embedding kind {kind!r}")

        representation_id = f"rep-{arm_id}-{kind}-{key}"
        vector = self._lookup(arm_id, key)

        if vector is None:
            payload = EmbeddingPayload(
                space_id=space_id,
                representation_id=representation_id,
                query_id=key if kind == "query" else None,
                candidate_id=key if kind == "candidate" else None,
                kind=kind,
                vector=None,
                failure_reason=MISSING_VECTOR_REASON,
            )
            filled = replace(
                envelope,
                consumed_coverage={"requested": 1, "produced": 0},
                raw_response_artifact_ref=None,
                absence_reason=SYNTHETIC_ABSENCE_REASON,
                provider_status="FAILED",
                per_item_errors=(MISSING_VECTOR_REASON,),
                wall_time_ms=None,
            )
            return EmbeddingRecord(envelope=filled, payload=payload)

        payload = EmbeddingPayload(
            space_id=space_id,
            representation_id=representation_id,
            query_id=key if kind == "query" else None,
            candidate_id=key if kind == "candidate" else None,
            kind=kind,
            vector=vector,
            failure_reason=None,
        )
        filled = replace(
            envelope,
            consumed_coverage={"requested": 1, "produced": 1},
            raw_response_artifact_ref=None,
            absence_reason=SYNTHETIC_ABSENCE_REASON,
            provider_status="SUCCESS",
            per_item_errors=(),
            wall_time_ms=None,
        )
        return EmbeddingRecord(envelope=filled, payload=payload)

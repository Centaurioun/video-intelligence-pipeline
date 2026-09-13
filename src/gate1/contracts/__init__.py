"""Gate-1 contract records and validator."""
from __future__ import annotations

from gate1.contracts.types import (
    BENCHMARK_STATUSES,
    GATE0_CONTINUATION_BASE_SHA,
    GATE0_TERMINAL_PARKED_STATE,
    SPEC_SHA,
    BenchmarkEnvelope,
    BenchmarkReport,
    CapabilityDescriptor,
    ComparisonContract,
    EmbeddingPayload,
    EmbeddingRecord,
    Judgment,
    PolicyDecision,
    RankedCandidate,
)
from gate1.contracts.validator import ContractError, validate_comparison

__all__ = [
    "BENCHMARK_STATUSES",
    "GATE0_CONTINUATION_BASE_SHA",
    "GATE0_TERMINAL_PARKED_STATE",
    "SPEC_SHA",
    "BenchmarkEnvelope",
    "BenchmarkReport",
    "CapabilityDescriptor",
    "ComparisonContract",
    "ContractError",
    "EmbeddingPayload",
    "EmbeddingRecord",
    "Judgment",
    "PolicyDecision",
    "RankedCandidate",
    "validate_comparison",
]

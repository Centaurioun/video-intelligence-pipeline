"""Gate-1 fake embedding seam and exact arm-local ranking contracts.

RED-first: the operation seam is local-only, the envelope/payload separation is
structural, and ranking is exact, arm-local, and label-free.
"""
from __future__ import annotations

import dataclasses
import inspect
from pathlib import Path

import pytest

from gate1.adapters.embedding import FakeEmbeddingAdapter
from gate1.contracts.types import (
    BenchmarkEnvelope,
    EmbeddingPayload,
    EmbeddingRecord,
)
from gate1.ranking import RankingError, rank_arm

WINDOW_DIGEST = "b" * 64
CONFIG_DIGEST = "c" * 64

VECTORS = {
    ("arm-a", "q1"): (1.0, 0.0),
    ("arm-a", "q2"): (1.0, 0.0),
    ("arm-a", "c1"): (1.0, 0.0),
    ("arm-a", "c2"): (0.0, 1.0),
    ("arm-b", "q1"): (1.0, 0.0),
    ("arm-b", "q2"): (0.0, 1.0),
    ("arm-b", "c1"): (1.0, 0.0),
    ("arm-b", "c2"): (0.0, 1.0),
}


def _envelope(arm_id: str, key: str) -> BenchmarkEnvelope:
    return BenchmarkEnvelope(
        record_id=f"env-{arm_id}-{key}",
        comparison_id="cmp-synthetic-001",
        run_id="syn-0000000000000000",
        attempt_id="attempt-1",
        arm_id=arm_id,
        input_refs=(f"rep-{arm_id}-{'query' if key.startswith('q') else 'candidate'}-{key}",),
        consumed_coverage={"requested": 1, "produced": 1},
        raw_response_artifact_ref=None,
        absence_reason=None,
        requested_model=f"fake-{arm_id}",
        resolved_backend="NOT_OBSERVED",
        config_digest=CONFIG_DIGEST,
        policy_decision_id="pol-syn-allow",
        provider_status="SUCCESS",
        per_item_errors=(),
        wall_time_ms=None,
    )


def _space(arm_id: str) -> str:
    return f"space-synthetic-{arm_id}"


def _record(adapter: FakeEmbeddingAdapter, arm_id: str, key: str) -> EmbeddingRecord:
    kind = "query" if key.startswith("q") else "candidate"
    return adapter.embed(arm_id, _space(arm_id), kind, key, envelope=_envelope(arm_id, key))


def test_fake_adapter_never_calls_a_provider():
    adapter = FakeEmbeddingAdapter(VECTORS)
    for arm_id, key in VECTORS:
        _record(adapter, arm_id, key)
    assert adapter.provider_calls == 0


def test_missing_fake_vector_is_an_operation_payload_failure_with_no_fallback():
    adapter = FakeEmbeddingAdapter(VECTORS)
    record = _record(adapter, "arm-a", "q9")
    assert record.payload.vector is None
    assert record.payload.failure_reason == "MISSING_FAKE_VECTOR"
    assert record.envelope.provider_status == "FAILED"
    assert "MISSING_FAKE_VECTOR" in record.envelope.per_item_errors
    assert adapter.provider_calls == 0


def test_envelope_and_payload_remain_structurally_distinct():
    adapter = FakeEmbeddingAdapter(VECTORS)
    record = _record(adapter, "arm-a", "q1")
    assert isinstance(record.envelope, BenchmarkEnvelope)
    assert isinstance(record.payload, EmbeddingPayload)
    assert not hasattr(record.payload, "arm_id")
    assert not hasattr(record.envelope, "vector")
    assert record.envelope.arm_id == "arm-a"
    assert record.envelope.run_id == "syn-0000000000000000"
    assert record.envelope.comparison_id == "cmp-synthetic-001"


def test_synthetic_envelope_fabricates_no_runtime_evidence():
    adapter = FakeEmbeddingAdapter(VECTORS)
    record = _record(adapter, "arm-b", "c2")
    assert record.envelope.resolved_backend == "NOT_OBSERVED"
    assert record.envelope.raw_response_artifact_ref is None
    assert record.envelope.absence_reason == "SYNTHETIC_INLINE_VECTOR"
    assert record.envelope.wall_time_ms is None


def test_representation_identity_is_deterministic_per_arm_kind_and_key():
    adapter = FakeEmbeddingAdapter(VECTORS)
    first = _record(adapter, "arm-a", "q1")
    second = _record(adapter, "arm-a", "q1")
    assert first.payload.representation_id == "rep-arm-a-query-q1"
    assert first.payload.representation_id == second.payload.representation_id
    assert _record(adapter, "arm-a", "c1").payload.representation_id == "rep-arm-a-candidate-c1"


def test_adapter_rejects_arm_identity_mismatch():
    adapter = FakeEmbeddingAdapter(VECTORS)
    with pytest.raises(Exception):
        adapter.embed("arm-b", _space("arm-b"), "query", "q1", envelope=_envelope("arm-a", "q1"))


def test_adapter_rejects_non_synthetic_backend_claim():
    adapter = FakeEmbeddingAdapter(VECTORS)
    envelope = dataclasses.replace(_envelope("arm-a", "q1"), resolved_backend="concrete-backend")
    with pytest.raises(Exception):
        adapter.embed("arm-a", _space("arm-a"), "query", "q1", envelope=envelope)


def test_rank_arm_orders_by_descending_score():
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    candidates = (_record(adapter, "arm-a", "c1"), _record(adapter, "arm-a", "c2"))
    ranked = rank_arm(query, candidates)
    assert [row.candidate_id for row in ranked] == ["c1", "c2"]
    assert [row.rank for row in ranked] == [1, 2]
    assert ranked[0].score == pytest.approx(1.0)
    assert ranked[1].score == pytest.approx(0.0)


def test_rank_arm_rejects_arm_mismatch():
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    candidates = (_record(adapter, "arm-b", "c1"),)
    with pytest.raises(RankingError):
        rank_arm(query, candidates)


def test_rank_arm_rejects_space_mismatch_within_an_arm():
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    candidate = _record(adapter, "arm-a", "c1")
    drifted = EmbeddingRecord(
        envelope=candidate.envelope,
        payload=dataclasses.replace(candidate.payload, space_id="space-other"),
    )
    with pytest.raises(RankingError):
        rank_arm(query, (drifted,))


@pytest.mark.parametrize(
    "bad_vector",
    [
        (),
        (0.0, 0.0),
        (float("nan"), 1.0),
        (float("inf"), 1.0),
        (1.0, 1.0),
    ],
)
def test_rank_arm_rejects_malformed_query_vectors(bad_vector):
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    broken = EmbeddingRecord(
        envelope=query.envelope,
        payload=dataclasses.replace(query.payload, vector=bad_vector),
    )
    with pytest.raises(RankingError):
        rank_arm(broken, (_record(adapter, "arm-a", "c1"),))


def test_rank_arm_rejects_malformed_candidate_vectors():
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    candidate = _record(adapter, "arm-a", "c1")
    broken = EmbeddingRecord(
        envelope=candidate.envelope,
        payload=dataclasses.replace(candidate.payload, vector=(0.0, 0.0)),
    )
    with pytest.raises(RankingError):
        rank_arm(query, (broken,))


def test_exact_ties_use_total_order_by_candidate_id_bytes():
    vectors = dict(VECTORS)
    vectors[("arm-a", "c3")] = (1.0, 0.0)
    adapter = FakeEmbeddingAdapter(vectors)
    query = _record(adapter, "arm-a", "q1")
    candidates = (_record(adapter, "arm-a", "c3"), _record(adapter, "arm-a", "c1"))
    ranked = rank_arm(query, candidates)
    assert [row.candidate_id for row in ranked] == ["c1", "c3"]
    assert ranked[0].score == ranked[1].score == pytest.approx(1.0)
    assert ranked[0].tie_key == (-1.0, b"c1")
    assert ranked[1].tie_key == (-1.0, b"c3")
    assert [row.rank for row in ranked] == [1, 2]


def test_failed_records_keep_no_primary_rank_but_remain_coverage_rows():
    adapter = FakeEmbeddingAdapter(VECTORS)
    query = _record(adapter, "arm-a", "q1")
    good = _record(adapter, "arm-a", "c1")
    missing = _record(adapter, "arm-a", "c9")
    ranked = rank_arm(query, (good, missing))
    by_id = {row.candidate_id: row for row in ranked}
    assert len(ranked) == 2
    assert by_id["c1"].coverage_status == "SELECTED"
    assert by_id["c1"].rank == 1
    assert by_id["c9"].coverage_status == "FAILED"
    assert by_id["c9"].rank is None
    assert by_id["c9"].score is None
    assert by_id["c9"].tie_key is None


def test_rank_arm_signature_has_no_label_or_judgment_input():
    parameters = set(inspect.signature(rank_arm).parameters)
    forbidden = {"gold", "gold_events", "judgment", "judgments", "label", "labels", "relevant"}
    assert parameters & forbidden == set(), f"ranker exposes label inputs: {parameters & forbidden}"


def test_gate1_sources_import_no_provider_network_or_model_library():
    root = Path(__file__).resolve().parents[3] / "src" / "gate1"
    forbidden = (
        "requests",
        "httpx",
        "urllib",
        "socket",
        "aiohttp",
        "openai",
        "google",
        "boto3",
        "torch",
        "transformers",
        "qdrant",
        "lancedb",
        "numpy",
        "scipy",
    )
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert f"import {token}" not in text, f"{path} imports forbidden module {token}"

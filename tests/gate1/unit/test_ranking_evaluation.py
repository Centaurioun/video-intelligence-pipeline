import inspect
import json
from pathlib import Path

import pytest

from gate1.accounting import AttemptRecord, UnitDisposition, account_units, freeze_population
from gate1.descriptors import RankingEnvelope
from gate1.errors import Gate1Error
from gate1.evaluation import (
    EvaluationReport,
    FrozenLabels,
    MetricRules,
    evaluate,
    recompute_outcome,
)
from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage
from gate1.ranking import (
    RankingInput,
    SealedRankingArtifact,
    rank,
    ranking_cache_identity,
    ranking_identity,
)
from gate1.synthetic import SyntheticSpec, produce_synthetic_arms
from gate1.types import AttemptId, Disposition, ExecutionStatus, UnitId


def fixture_spec(**updates):
    values = {
        "comparison_id": "cmp-1",
        "protocol_id": "proto-1",
        "arm_ids": ("arm-a", "arm-b"),
        "query_ids": ("q1", "q2"),
        "candidate_ids": ("c1", "c2", "c3"),
        "scores": {
            "arm-a": {"q1": {"c1": 0.5, "c2": 0.9, "c3": 0.1}, "q2": {"c1": 0.2, "c2": 0.2, "c3": 0.7}},
            "arm-b": {"q1": {"c1": 0.9, "c2": 0.1, "c3": 0.4}, "q2": {"c1": 0.3, "c2": 0.8, "c3": 0.3}},
        },
    }
    values.update(updates)
    return SyntheticSpec(**values)


def arm_input(**spec_updates):
    return produce_synthetic_arms(fixture_spec(**spec_updates))[0]


def with_lineage(ranking_input, registry, artifact_id):
    return RankingInput(
        comparison_id=ranking_input.comparison_id,
        protocol_id=ranking_input.protocol_id,
        arm_id=ranking_input.arm_id,
        query_ids=ranking_input.query_ids,
        candidate_ids=ranking_input.candidate_ids,
        scores=ranking_input.scores,
        lineage=registry,
        lineage_artifact_id=artifact_id,
    )


def test_synthetic_arm_outputs_are_repeatable():
    left = produce_synthetic_arms(fixture_spec())
    right = produce_synthetic_arms(fixture_spec())
    assert len(left) == len(fixture_spec().arm_ids) == 2
    assert [arm.arm_id for arm in left] == [arm.arm_id for arm in right]
    assert [ranking_identity(arm) for arm in left] == [ranking_identity(arm) for arm in right]
    # Byte-identical sealed rankings for equal frozen non-label inputs.
    assert [rank(arm).canonical_bytes for arm in left] == [rank(arm).canonical_bytes for arm in right]
    assert [rank(arm).digest for arm in left] == [rank(arm).digest for arm in right]
    assert rank(left[0]).canonical_bytes


def test_ranker_uses_frozen_candidate_universe_and_tie_order():
    sealed = rank(arm_input())
    assert isinstance(sealed, SealedRankingArtifact)
    assert set(sealed.candidate_ids) == {"c1", "c2", "c3"}
    assert sealed.ranking["q1"] == ("c2", "c1", "c3")
    # q2 ties c1 and c2 at 0.2: the deterministic tie break uses candidate identity.
    assert sealed.ranking["q2"] == ("c3", "c1", "c2")


def test_ranker_has_no_label_parameter():
    parameters = list(inspect.signature(rank).parameters)
    assert parameters == ["ranking_input"]
    for term in ("label", "gold", "judgment", "judgement", "reviewer", "adjudication", "metric", "report"):
        assert not any(term in name.lower() for name in parameters)


def test_rank_input_rejects_eval_envelope_and_label_ref():
    labels = ArtifactNode("labels-v1", Stage.EVALUATION, payload={"values": [1, 0]})
    referencing = ArtifactRegistry([ArtifactNode("rank-1", Stage.RANKING, input_refs=(ArtifactRef("labels-v1"),)), labels])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        rank(with_lineage(arm_input(), referencing, "rank-1"))
    # An evaluation-only envelope content in a ranking node is rejected too.
    enveloped = ArtifactRegistry([
        ArtifactNode("rank-2", Stage.RANKING, payload=RankingEnvelope({"gold_label_refs": [{"artifact_id": "labels-v1"}]})),
        labels,
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        rank(with_lineage(arm_input(), enveloped, "rank-2"))
    # A clean ranking lineage still validates.
    clean = ArtifactRegistry([ArtifactNode("rank-3", Stage.RANKING)])
    assert rank(with_lineage(arm_input(), clean, "rank-3")).digest


def test_ranking_identity_preimage_excludes_label_digest():
    plain = arm_input()
    labels = ArtifactNode("labels-v1", Stage.EVALUATION, payload={"label_digest": "a" * 64})
    registry = ArtifactRegistry([ArtifactNode("rank-1", Stage.RANKING), labels])
    with_labels = with_lineage(plain, registry, "rank-1")
    # Label material present in the lineage cannot enter the ranking identity preimage.
    assert ranking_identity(plain) == ranking_identity(with_labels)
    assert rank(plain).digest == rank(with_labels).digest


def test_ranking_cache_identity_excludes_label_digest():
    plain = arm_input()
    labels = ArtifactNode("labels-v1", Stage.EVALUATION, payload={"label_version_ref": "labels-v1"})
    registry = ArtifactRegistry([ArtifactNode("rank-1", Stage.RANKING), labels])
    with_labels = with_lineage(plain, registry, "rank-1")
    assert ranking_cache_identity(plain) == ranking_cache_identity(with_labels)


def test_synthetic_provider_shaped_descriptor_does_not_resolve_provider():
    scores = dict(fixture_spec().scores)
    scores["vendor-x/model-y"] = scores.pop("arm-a")
    spec = fixture_spec(arm_ids=("vendor-x/model-y", "arm-b"), scores=scores)
    arms = produce_synthetic_arms(spec)
    assert [arm.arm_id for arm in arms] == ["vendor-x/model-y", "arm-b"]
    for arm in arms:
        # A provider-shaped identifier stays opaque data; nothing is resolved against it.
        assert not hasattr(arm, "resolved_model")
        assert not hasattr(arm, "provider_status")
        assert not hasattr(arm, "runtime_status")


def test_measured_resources_are_outcomes_not_ranker_controls():
    signature = " ".join(inspect.signature(rank).parameters).lower()
    for term in ("latency", "memory", "wall_clock", "resource", "duration", "runtime"):
        assert term not in signature
    sealed = rank(arm_input())
    for term in ("latency", "memory", "wall_clock", "resource", "duration", "runtime"):
        assert not any(term in field for field in sealed.__dataclass_fields__)


# ---------------------------------------------------------------------------
# Task 8: downstream metrics and validity/outcome recomputation
# ---------------------------------------------------------------------------

RULE = MetricRules("mean_label", 0.5, ">=", "fail when the mean label falls below the frozen threshold")


def accounted(*unit_values):
    population = freeze_population([UnitId(value) for value in unit_values], [])
    rows = [
        UnitDisposition(
            UnitId(value), Disposition.SUCCEEDED,
            (AttemptRecord(AttemptId(f"a-{value}"), ExecutionStatus.SUCCEEDED),),
            AttemptId(f"a-{value}"),
        )
        for value in unit_values
    ]
    return population, account_units(population, rows)


def test_invalid_protocol_cannot_emit_pass_or_conclusion():
    report = recompute_outcome("SUCCEEDED", "INVALID_PROTOCOL", RULE, {"mean_label": 0.99})
    assert report.validity == "INVALID_PROTOCOL"
    assert report.outcome == "NO_CONCLUSION" != "PASS"
    for term in ("winner", "promot", "superior"):
        assert term not in report.conclusion.lower()


def test_valid_negative_result_is_valid_fail():
    result = recompute_outcome("SUCCEEDED", "VALID", RULE, {"mean_label": 0.10})
    assert (result.validity, result.outcome) == ("VALID", "FAIL")


def test_valid_execution_failure_can_remain_valid_fail():
    result = recompute_outcome("FAILED", "VALID", RULE, {"mean_label": 0.10})
    assert (result.validity, result.outcome) == ("VALID", "FAIL")
    # A fully accounted failure is admissible negative evidence and can never become a PASS.
    assert result.outcome != "PASS"


@pytest.mark.parametrize("status", ["NOT_RUN", "BLOCKED"])
def test_missing_prerequisite_is_not_run_not_quality_fail(status):
    result = recompute_outcome(status, "VALID", RULE, {"mean_label": 0.0})
    assert result.outcome == "NO_CONCLUSION"
    assert result.outcome != "FAIL"


def test_unknown_validity_fails_closed():
    with pytest.raises(Gate1Error, match="UNKNOWN_VALIDITY"):
        recompute_outcome("SUCCEEDED", "UNKNOWN", RULE, {"mean_label": 0.99})
    with pytest.raises(Gate1Error, match="INVALID_VALIDITY"):
        recompute_outcome("SUCCEEDED", "PROBABLY_FINE", RULE, {"mean_label": 0.99})


def test_pure_recomputation_does_not_accept_caller_conclusion():
    parameters = set(inspect.signature(recompute_outcome).parameters)
    assert "conclusion" not in parameters and "outcome" not in parameters
    with pytest.raises(TypeError):
        recompute_outcome("SUCCEEDED", "VALID", RULE, {"mean_label": 0.99}, conclusion="PASS")


def test_label_revision_changes_evaluation_result_without_reranking():
    sealed = rank(arm_input())
    bytes_before, digest_before = sealed.canonical_bytes, sealed.digest
    _, accounting = accounted("u1", "u2")
    labels_v1 = FrozenLabels(("u1", "u2"), {"u1": 0.9, "u2": 0.9}, "labels-v1")
    labels_v2 = FrozenLabels(("u1", "u2"), {"u1": 0.1, "u2": 0.1}, "labels-v2")
    first = evaluate(sealed, labels_v1, RULE, accounting, "SUCCEEDED")
    second = evaluate(sealed, labels_v2, RULE, accounting, "SUCCEEDED")
    assert isinstance(first, EvaluationReport)
    assert (first.outcome, second.outcome) == ("PASS", "FAIL")
    assert first.label_version == "labels-v1" and second.label_version == "labels-v2"
    # Revising labels changed the evaluation result and left the sealed ranking untouched.
    assert sealed.canonical_bytes == bytes_before and sealed.digest == digest_before
    assert rank(arm_input()).canonical_bytes == bytes_before


def test_evaluation_rejects_a_shrunk_denominator():
    sealed = rank(arm_input())
    _, accounting = accounted("u1", "u2")
    short = FrozenLabels(("u1",), {"u1": 0.9}, "labels-v1")
    with pytest.raises(Gate1Error, match="FROZEN_DENOMINATOR_MISMATCH"):
        evaluate(sealed, short, RULE, accounting, "SUCCEEDED")


def test_evaluation_report_projection_matches_closed_schema():
    schema = json.loads((Path(__file__).parents[3] / "schemas" / "gate1" / "evaluation_report.v1.json").read_text())
    sealed = rank(arm_input())
    _, accounting = accounted("u1", "u2")
    labels = FrozenLabels(("u1", "u2"), {"u1": 0.9, "u2": 0.9}, "labels-v1")
    projection = evaluate(sealed, labels, RULE, accounting, "SUCCEEDED").to_canonical_projection()
    assert set(projection) == set(schema["required"]) == set(schema["properties"])
    assert projection["schema_version"] == schema["properties"]["schema_version"]["const"]
    json.dumps(projection)


def test_quarantine_invalidates_the_protocol_rather_than_failing_quality():
    population = freeze_population([UnitId("u1")], [])
    quarantined = UnitDisposition(
        UnitId("u1"), Disposition.QUARANTINED,
        (AttemptRecord(AttemptId("a1"), ExecutionStatus.BLOCKED, "protocol invalid"),),
        AttemptId("a1"), "protocol invalid",
    )
    accounting = account_units(population, [quarantined])
    sealed = rank(arm_input())
    labels = FrozenLabels(("u1",), {"u1": 0.99}, "labels-v1")
    report = evaluate(sealed, labels, RULE, accounting, "SUCCEEDED")
    assert report.validity == "INVALID_PROTOCOL"
    assert report.outcome == "NO_CONCLUSION"


def test_evaluation_rejects_a_substituted_unit_set():
    """Equal cardinality but disjoint identities: the frozen denominator is substituted, not shrunk."""
    sealed = rank(arm_input())
    _, accounting = accounted("u1", "u2")
    substituted = FrozenLabels(("zzz-1", "zzz-2"), {"zzz-1": 0.99, "zzz-2": 0.99}, "labels-v1")
    with pytest.raises(Gate1Error, match="FROZEN_DENOMINATOR_MISMATCH"):
        evaluate(sealed, substituted, RULE, accounting, "SUCCEEDED")

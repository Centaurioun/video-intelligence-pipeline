import inspect

import pytest

from gate1.descriptors import RankingEnvelope
from gate1.errors import Gate1Error
from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage
from gate1.ranking import (
    RankingInput,
    SealedRankingArtifact,
    rank,
    ranking_cache_identity,
    ranking_identity,
)
from gate1.synthetic import SyntheticSpec, produce_synthetic_arms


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

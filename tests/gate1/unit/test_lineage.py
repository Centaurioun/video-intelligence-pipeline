import hashlib

import pytest

from gate1.errors import Gate1Error
from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage, validate_lineage


def node(key, stage, *, refs=(), payload=None, identity=None, identity_material=None, digest_inputs=None,
         cache=None, cache_identity=None,
         sealed_bytes=None, sealed_digest=None):
    return ArtifactNode(
        artifact_id=key, stage=stage, input_refs=tuple(ArtifactRef(ref) for ref in refs),
        payload={} if payload is None else payload,
        identity_material=(identity if identity is not None else identity_material) or {},
        digest_inputs={} if digest_inputs is None else digest_inputs,
        cache_identity=(cache if cache is not None else cache_identity) or {},
        sealed_bytes=sealed_bytes, sealed_digest=sealed_digest,
    )


def test_transitive_label_ref_is_rejected_through_intermediate():
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, refs=["transform-1"]),
        node("transform-1", Stage.CANDIDATE, refs=["judgment-1"]),
        node("judgment-1", Stage.EVALUATION, payload={"judgment": "synthetic"}),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


@pytest.mark.parametrize("stage", [Stage.RANKING, Stage.CANDIDATE, Stage.ARM_OUTPUT])
@pytest.mark.parametrize("channel", ["payload", "identity_material", "digest_inputs", "cache_identity"])
def test_pre_evaluation_stages_reject_label_on_every_identity_channel(stage, channel):
    registry = ArtifactRegistry([node("rank-1", stage, **{channel: {"label_version_ref": "labels-v1"}})])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], stage)


def test_nested_alias_to_label_artifact_is_resolved_transitively():
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, payload={"manifest": {"parents": [{"artifact_id": "label-blob"}]}}),
        node("label-blob", Stage.EVALUATION, payload={"values": [1, 0]}),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


@pytest.mark.parametrize("field", ["gold_label_digest", "judgment_ref", "reviewer_identity", "metric_report_ref"])
def test_label_digests_and_evaluation_identity_aliases_are_rejected(field):
    registry = ArtifactRegistry([node("rank-1", Stage.RANKING, identity={field: "opaque-value"})])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_evaluation_envelope_references_sealed_ranking_after_sealing():
    sealed = b'{"ranked":["a","b"]}'
    ranking = node("ranking-1", Stage.RANKING, sealed_bytes=sealed,
                   sealed_digest=hashlib.sha256(sealed).hexdigest())
    evaluation = node("evaluation-1", Stage.EVALUATION, refs=["ranking-1", "labels-v1"],
                      payload={"label_version_ref": "labels-v1"})
    registry = ArtifactRegistry([ranking, evaluation, node("labels-v1", Stage.EVALUATION)])
    result = validate_lineage(registry, ["evaluation-1"], Stage.EVALUATION)
    assert result == ("ranking-1", "labels-v1", "evaluation-1")


def test_downstream_label_revision_does_not_change_sealed_ranking_identity():
    sealed = b'{"ranked":["a","b"]}'
    digest = hashlib.sha256(sealed).hexdigest()
    ranking = node("ranking-1", Stage.RANKING, sealed_bytes=sealed, sealed_digest=digest,
                   identity={"query": "q1", "candidate_set": ["a", "b"]},
                   digest_inputs={"query": "q1", "candidate_set": ["a", "b"]},
                   cache={"query": "q1", "candidate_set": ["a", "b"]})
    registry_a = ArtifactRegistry([ranking, node("labels-v1", Stage.EVALUATION)])
    registry_b = ArtifactRegistry([ranking, node("labels-v2", Stage.EVALUATION)])
    validate_lineage(registry_a, ["ranking-1"], Stage.RANKING)
    validate_lineage(registry_b, ["ranking-1"], Stage.RANKING)
    downstream_a = node("eval-a", Stage.EVALUATION, refs=["ranking-1", "labels-v1"])
    downstream_b = node("eval-b", Stage.EVALUATION, refs=["ranking-1", "labels-v2"])
    assert downstream_a.artifact_id != downstream_b.artifact_id
    assert ranking.sealed_bytes == sealed
    assert ranking.sealed_digest == digest
    assert ranking.identity_material == {"query": "q1", "candidate_set": ("a", "b")}
    assert ranking.cache_identity == {"query": "q1", "candidate_set": ("a", "b")}
    with pytest.raises(TypeError):
        ranking.identity_material["label_version_ref"] = "labels-v2"
    assert ranking.sealed_bytes == sealed
    assert ranking.sealed_digest == digest


@pytest.mark.parametrize("nodes,root", [
    ([node("rank", Stage.RANKING, refs=["missing"])], "rank"),
    ([node("rank", Stage.RANKING, refs=["other"]), node("other", Stage.RANKING, refs=["rank"])], "rank"),
])
def test_dangling_and_cyclic_lineage_are_rejected(nodes, root):
    with pytest.raises(Gate1Error):
        validate_lineage(ArtifactRegistry(nodes), [root], Stage.RANKING)

import hashlib
from collections.abc import Mapping

import pytest

from gate1.descriptors import RankingEnvelope
from gate1.errors import Gate1Error
from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage, validate_lineage
from gate1.types import ArtifactId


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


_CONTAMINANT_CHANNELS = (
    "direct_field",
    "envelope",
    "intermediate_lineage",
    "artifact_identity",
    "digest_preimage",
    "cache_identity",
)


def contaminated_nodes(stage, channel):
    """Build one pre-evaluation root carrying a label contaminant on exactly one channel."""
    if channel == "direct_field":
        return [node("root-1", stage, payload={"label_version_ref": "labels-v1"})]
    if channel == "envelope":
        envelope = RankingEnvelope({"arm_id": "arm-1", "gold_label_refs": [{"artifact_id": "labels-v1"}]})
        return [node("root-1", stage, payload=envelope)]
    if channel == "intermediate_lineage":
        return [
            node("root-1", stage, refs=["transform-1"]),
            node("transform-1", Stage.CANDIDATE, refs=["labels-v1"]),
            node("labels-v1", Stage.EVALUATION),
        ]
    if channel == "artifact_identity":
        # An alias key that is not "artifact_id": only typed identity resolution can find it.
        return [
            node("root-1", stage, payload={"upstream": "labels-v1"}),
            node("labels-v1", Stage.EVALUATION),
        ]
    if channel == "digest_preimage":
        return [node("root-1", stage, digest_inputs=b'{"gold_label": "labels-v1"}')]
    if channel == "cache_identity":
        return [node("root-1", stage, cache_identity={"label_version_ref": "labels-v1"})]
    raise AssertionError(channel)


@pytest.mark.parametrize("stage", [Stage.RANKING, Stage.CANDIDATE, Stage.ARM_OUTPUT])
@pytest.mark.parametrize("channel", _CONTAMINANT_CHANNELS)
def test_pre_evaluation_stages_reject_label_on_every_channel(stage, channel):
    registry = ArtifactRegistry(contaminated_nodes(stage, channel))
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["root-1"], stage)


def test_alias_key_indirection_to_evaluation_artifact_is_rejected():
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, payload={"upstream": "label-blob"}),
        node("label-blob", Stage.EVALUATION, payload={"values": [1, 0]}),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_label_free_alias_resolving_to_evaluation_artifact_is_rejected():
    # Both the key and the value are innocuous: only typed identity resolution can find this edge.
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, payload={"upstream": "artifact-9"}),
        node("artifact-9", Stage.EVALUATION, payload={"values": [1, 0]}),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_envelope_object_is_projected_immutably_and_rejected():
    envelope = RankingEnvelope({"arm_id": "arm-1", "gold_label_refs": [{"artifact_id": "labels-v1"}]})
    carriernode = node("rank-1", Stage.RANKING, payload=envelope)
    # The registration must project the envelope into a frozen structure, not retain it.
    assert isinstance(carriernode.payload, Mapping)
    with pytest.raises(TypeError):
        carriernode.payload["arm_id"] = "arm-2"
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(ArtifactRegistry([carriernode]), ["rank-1"], Stage.RANKING)


@pytest.mark.parametrize("channel,contaminant", [
    ("digest_inputs", b'{"gold_label": "labels-v1"}'),
    ("payload", "gold_label_ref:labels-v1"),
    ("identity_material", '{"judgment_ref": "labels-v1"}'),
])
def test_bytes_and_string_channels_cannot_carry_labels(channel, contaminant):
    registry = ArtifactRegistry([node("rank-1", Stage.RANKING, **{channel: contaminant})])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_unsealed_evaluation_root_is_rejected():
    registry = ArtifactRegistry([
        node("eval-1", Stage.EVALUATION, refs=["labels-v1"]),
        node("labels-v1", Stage.EVALUATION),
    ])
    with pytest.raises(Gate1Error, match="UNSEALED_EVALUATION_LINEAGE"):
        validate_lineage(registry, ["eval-1"], Stage.EVALUATION)


def test_deep_lineage_chain_raises_gate1_error_instead_of_recursion_error():
    depth = 1200
    nodes = [node(f"n{index}", Stage.RANKING, refs=[f"n{index + 1}"]) for index in range(depth)]
    nodes.append(node(f"n{depth}", Stage.RANKING))
    with pytest.raises(Gate1Error, match="ARTIFACT_LINEAGE_DEPTH_EXCEEDED"):
        validate_lineage(ArtifactRegistry(nodes), ["n0"], Stage.RANKING)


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

    def sealed_ranking():
        # A distinct object per label version: identity equality must not be an artefact of sharing.
        return node("ranking-1", Stage.RANKING, sealed_bytes=sealed, sealed_digest=digest,
                    identity={"query": "q1", "candidate_set": ["a", "b"]},
                    digest_inputs={"query": "q1", "candidate_set": ["a", "b"]},
                    cache={"query": "q1", "candidate_set": ["a", "b"]})

    ranking_a, ranking_b = sealed_ranking(), sealed_ranking()
    # The ranking lineage is validated for real, under both label sets, and is label-independent.
    assert validate_lineage(ArtifactRegistry([ranking_a, node("labels-v1", Stage.EVALUATION)]),
                            ["ranking-1"], Stage.RANKING) == ("ranking-1",)
    assert validate_lineage(ArtifactRegistry([ranking_b, node("labels-v2", Stage.EVALUATION)]),
                            ["ranking-1"], Stage.RANKING) == ("ranking-1",)
    assert ranking_a.sealed_bytes == ranking_b.sealed_bytes == sealed
    assert ranking_a.sealed_digest == ranking_b.sealed_digest == digest
    assert ranking_a.identity_material == ranking_b.identity_material
    assert ranking_a.cache_identity == ranking_b.cache_identity

    # Two evaluation roots over the same sealed ranking but different label versions verify separately.
    assert validate_lineage(
        ArtifactRegistry([ranking_a, node("eval-a", Stage.EVALUATION, refs=["ranking-1", "labels-v1"]),
                          node("labels-v1", Stage.EVALUATION)]),
        ["eval-a"], Stage.EVALUATION) == ("ranking-1", "labels-v1", "eval-a")
    assert validate_lineage(
        ArtifactRegistry([ranking_b, node("eval-b", Stage.EVALUATION, refs=["ranking-1", "labels-v2"]),
                          node("labels-v2", Stage.EVALUATION)]),
        ["eval-b"], Stage.EVALUATION) == ("ranking-1", "labels-v2", "eval-b")

    # Revising labels still cannot mutate the sealed ranking bytes or digest.
    with pytest.raises(TypeError):
        ranking_a.identity_material["label_version_ref"] = "labels-v2"
    assert ranking_a.sealed_bytes == sealed and ranking_a.sealed_digest == digest
    assert ranking_b.sealed_bytes == sealed and ranking_b.sealed_digest == digest


@pytest.mark.parametrize("nodes,root,code", [
    ([node("rank", Stage.RANKING, refs=["missing"])], "rank", "DANGLING_ARTIFACT_REFERENCE"),
    ([node("rank", Stage.RANKING, refs=["other"]), node("other", Stage.RANKING, refs=["rank"])], "rank",
     "ARTIFACT_LINEAGE_CYCLE"),
])
def test_dangling_and_cyclic_lineage_are_rejected(nodes, root, code):
    with pytest.raises(Gate1Error, match=code):
        validate_lineage(ArtifactRegistry(nodes), [root], Stage.RANKING)


def test_label_content_in_sealed_bytes_is_rejected():
    """Whole-branch review: the firewall must also inspect an artifact's sealed preimage."""
    sealed = b'{"ranked":["a"],"gold_label":"u1=1"}'
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, sealed_bytes=sealed,
             sealed_digest=hashlib.sha256(sealed).hexdigest()),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_label_free_sealed_bytes_still_validate():
    sealed = b'{"ranked":["a","b"]}'
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, sealed_bytes=sealed,
             sealed_digest=hashlib.sha256(sealed).hexdigest()),
    ])
    assert validate_lineage(registry, ["rank-1"], Stage.RANKING) == ("rank-1",)


# --- Root-J Cycle-5 repairs: lineage discovery completeness (lane L01 findings) ---

_PREIMAGE_CHANNELS = ("payload", "identity_material", "digest_inputs", "cache_identity", "sealed_bytes")


def _contaminated_root(stage, channel, contaminant):
    """A pre-evaluation root whose only label dependency hides in one channel."""
    sealed = contaminant if channel == "sealed_bytes" else None
    kwargs = {channel: contaminant} if channel != "sealed_bytes" else {}
    if channel == "payload":
        kwargs = {"payload": contaminant}
    elif channel == "identity_material":
        kwargs = {"identity_material": contaminant}
    elif channel == "digest_inputs":
        kwargs = {"digest_inputs": contaminant}
    elif channel == "cache_identity":
        kwargs = {"cache_identity": contaminant}
    elif channel == "sealed_bytes":
        raw = sealed.encode("utf-8") if isinstance(sealed, str) else sealed
        kwargs = {"sealed_bytes": raw, "sealed_digest": hashlib.sha256(bytes(raw)).hexdigest()}
    return [
        node("root-1", stage, **kwargs),
        node("labels-v1", Stage.EVALUATION, payload={"values": [1, 0]}),
    ]


@pytest.mark.parametrize("channel", _PREIMAGE_CHANNELS)
@pytest.mark.parametrize("wrapper", [str, lambda t: t.encode("utf-8")])
def test_json_text_preimage_reference_is_discovered(channel, wrapper):
    """D1: a JSON *text* preimage naming a registered EVALUATION artifact is a real edge.

    The identifier is deliberately absent from every label term, so only typed reference
    discovery can find it; the dict form of the same content is already rejected.
    """
    contaminant = wrapper('{"upstream": "labels-v1"}')
    registry = ArtifactRegistry(_contaminated_root(Stage.RANKING, channel, contaminant))
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["root-1"], Stage.RANKING)


@pytest.mark.parametrize("stage", [Stage.RANKING, Stage.CANDIDATE, Stage.ARM_OUTPUT])
def test_reference_in_key_position_is_discovered(stage):
    """D1: a reference used as a mapping *key* is still a dependency."""
    registry = ArtifactRegistry([
        node("root-1", stage, payload={"labels-v1": "unused"}),
        node("labels-v1", Stage.EVALUATION, payload={"values": [1, 0]}),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["root-1"], stage)


@pytest.mark.parametrize("key", [
    "gold_standard_refs", "goldStandard", "goldLabelRefs", "evaluationMetricReport", "unlabeled_rows",
])
def test_label_bearing_key_variants_are_rejected(key):
    """D3: label-bearing keys must not need an exact whole-word spelling."""
    registry = ArtifactRegistry([node("root-1", Stage.RANKING, payload={key: {"u1": 0.9}})])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["root-1"], Stage.RANKING)


def test_self_sealed_evaluation_root_does_not_satisfy_the_sealed_input_requirement():
    """D2: 'sealed reached' must mean a sealed RANKING input, not any sealed node."""
    sealed = b'{"evaluation": "own output"}'
    registry = ArtifactRegistry([
        node("eval-1", Stage.EVALUATION, sealed_bytes=sealed,
             sealed_digest=hashlib.sha256(sealed).hexdigest()),
    ])
    with pytest.raises(Gate1Error, match="UNSEALED_EVALUATION_LINEAGE"):
        validate_lineage(registry, ["eval-1"], Stage.EVALUATION)


def test_sealed_candidate_does_not_satisfy_the_sealed_input_requirement():
    """D2: only a sealed artifact whose own stage is RANKING counts."""
    sealed = b'{"candidate": "x"}'
    registry = ArtifactRegistry([
        node("eval-1", Stage.EVALUATION, refs=["cand-1"]),
        node("cand-1", Stage.CANDIDATE, sealed_bytes=sealed,
             sealed_digest=hashlib.sha256(sealed).hexdigest()),
    ])
    with pytest.raises(Gate1Error, match="UNSEALED_EVALUATION_LINEAGE"):
        validate_lineage(registry, ["eval-1"], Stage.EVALUATION)


def test_sealed_ranking_input_still_satisfies_evaluation():
    """D2 must not break the legitimate satisfied case."""
    ranked = b'{"ranked": ["a"]}'
    registry = ArtifactRegistry([
        node("eval-1", Stage.EVALUATION, refs=["rank-1"]),
        node("rank-1", Stage.RANKING, sealed_bytes=ranked,
             sealed_digest=hashlib.sha256(ranked).hexdigest()),
    ])
    assert validate_lineage(registry, ["eval-1"], Stage.EVALUATION) == ("rank-1", "eval-1")


def test_deeply_nested_payload_fails_closed_with_a_typed_error():
    """D4: structural nesting must not escape as a raw ``RecursionError``.

    The channel is frozen when the node is constructed, so the refusal may happen at
    construction or at validation; either way it must be a typed ``Gate1Error``.
    """
    deep = []
    cursor = deep
    for _ in range(600):
        child = []
        cursor.append(child)
        cursor = child
    with pytest.raises(Gate1Error):
        registry = ArtifactRegistry([node("root-1", Stage.RANKING, payload=deep)])
        validate_lineage(registry, ["root-1"], Stage.RANKING)


def test_deeply_nested_json_text_fails_closed_with_a_typed_error():
    """D4: a pathological textual preimage must not escape as a raw ``RecursionError``."""
    with pytest.raises(Gate1Error):
        registry = ArtifactRegistry([
            node("root-1", Stage.RANKING, digest_inputs=("[" * 2000 + "]" * 2000).encode("utf-8")),
        ])
        validate_lineage(registry, ["root-1"], Stage.RANKING)


def test_cyclic_payload_fails_closed_with_a_typed_error():
    """D4: a self-referential container must not escape as a raw ``RecursionError``."""
    cyclic: list = []
    cyclic.append(cyclic)
    with pytest.raises(Gate1Error):
        registry = ArtifactRegistry([node("root-1", Stage.RANKING, payload=cyclic)])
        validate_lineage(registry, ["root-1"], Stage.RANKING)


def test_bytearray_channel_is_frozen_not_retained_by_identity():
    """D5: a channel value must never retain a caller-owned mutable reference."""
    blob = bytearray(b'{"ranked": ["a"]}')
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, sealed_bytes=blob,
             sealed_digest=hashlib.sha256(bytes(blob)).hexdigest()),
    ])
    stored = registry.get(ArtifactId("rank-1")).sealed_bytes
    assert stored is not blob
    assert not isinstance(stored, bytearray)
    assert isinstance(stored, bytes)
    # Mutating the caller's buffer afterwards must not change what was registered.
    before = bytes(stored)
    blob.extend(b'{"gold_label": "u1=1"}')
    assert registry.get(ArtifactId("rank-1")).sealed_bytes == before


@pytest.mark.parametrize("encode", [
    lambda t: t.encode("utf-8").hex(),
    lambda t: __import__("base64").b64encode(t.encode("utf-8")).decode("ascii"),
])
def test_encoded_label_preimage_is_discovered(encode):
    """D6: a hex/base64-encoded label document must not bypass the scan."""
    document = '{"gold_label": {"u1": 1.0}}'
    registry = ArtifactRegistry([
        node("rank-1", Stage.RANKING, digest_inputs=encode(document)),
    ])
    with pytest.raises(Gate1Error, match="LABEL_FIREWALL_VIOLATION"):
        validate_lineage(registry, ["rank-1"], Stage.RANKING)


def test_legitimate_sealed_binary_ranking_preimage_is_accepted():
    """D7: a sealed non-UTF-8 ranking preimage is a legitimate evaluation input.

    No label scan runs on the evaluation traversal, so an undecodable binary preimage
    must not be refused merely for being binary.
    """
    ranked = bytes(range(256))
    registry = ArtifactRegistry([
        node("eval-1", Stage.EVALUATION, refs=["rank-1"]),
        node("rank-1", Stage.RANKING, sealed_bytes=ranked,
             sealed_digest=hashlib.sha256(ranked).hexdigest()),
    ])
    assert validate_lineage(registry, ["eval-1"], Stage.EVALUATION) == ("rank-1", "eval-1")

"""R5 (mapping / relation authority) — permanent RED regressions for BLOCKER-9.

Lane:  gen2 / R5-relations
Branch: gen2/R5-relations
Base SHA (unfixed): 6a38c5522ccac6c385bbcd567aa08633c4d94f26

AUTHORITY (quoted verbatim)

- ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:120-124`` (FR-12, MAJOR):
  **Required result:** "overlap/duplicate relations require same attributable coordinate space
  or validated mapping."
  **Acceptance:** "numerically equal incompatible-domain intervals cannot become Match relations
  without proof."
- ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76`` (FR-04, BLOCKER):
  **Required result:** "exact/quantized/unverified status is computed from exact-rational
  transform eligibility and actual sampled round-trip evidence, not caller-declared residuals."
  **Acceptance:** "forged zero residual cannot manufacture `exact`."
- ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:165`` (§6 dependency constraints):
  "FR-04 precedes FR-12 and FR-15 mapping use."
- ``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:318`` (T10, FROZEN):
  "if the residual cannot be bounded, the hop is **`unverified`** and cannot support a binding or a
  technical `PASS`."
- ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md:252-263``
  (BLOCKER-9, CONFIRMED): ``relations.py:26-34`` (``_mapping_proof``) "accepts any mapping with
  ``reconstruction is False``, a non-``None`` ``residual``, a truthy ``validated_sample`` and a
  non-empty reference; it never consults ``computed_exactness``, ``may_support_binding`` or
  ``validate_hop``." ``relations.py:37-44`` (``_licensing_proof``) "returns the first such mapping
  without checking that it relates the two compared coordinate spaces."

WHAT THIS MODULE ASSERTS (secure end state on the exact base SHA)

1. A mapping whose *computed* FR-04 status is ``unverified`` — equivalently
   ``may_support_binding() is False`` / ``validate_hop(m) == "unverified"`` — must never license a
   cross-space ``DUPLICATE``/``OVERLAP`` (claim a).
2. A genuinely validated mapping whose declared domains (``from_domain``/``to_domain``, or the
   ``hop`` it names: ``source_pts_to_frame``, ``frame_to_proxy``, ``proxy_to_timeline``,
   ``timeline_to_rendered``) do not *connect the two compared coordinate spaces* must not license
   the relation (claim b). Mere intersection with one side is not connection.
3. A caller-authored bare ``dict`` carrying only the four legacy truthy fields
   (``reconstruction``/``residual``/``validated_sample``/``mapping_id``) proves nothing and must
   not license (claim c).

INTERFACE ASSUMED BY THIS MODULE — the GREEN lane must honour it (mirrors
``tests/gate3/test_fr12_match_comparability.py`` §INTERFACE_ASSUMED):

- ``determine_relations(records, mappings=None)`` keeps its signature; ``mappings`` accepts
  ``gate3.mapping.MappingArtifact.to_record()`` shaped records (plain dicts) and, additionally,
  dict subclasses that expose the artifact attribute API.
- A ``unverified`` mapping is inadmissible for relation authority, so the pair falls back to
  ``NO_DETERMINATION`` with ``candidates`` preserved and no ``relations`` entry.
- FR-04 status may be consumed either recomputed from the record's transform evidence
  (``method``/``params``/``validated_sample``/``residual``/``hop``) or via the artifact's public
  projection; a caller-forged ``exactness`` token on a record that carries no recognizable
  provenance/transform evidence is not authority.
- Over-rejection is forbidden: a genuinely validated mapping whose hop connects the two compared
  domains MUST still license the mapped relation, and same-space relations are unaffected.

The fixture builders below assert their own FR-04 projection (``exactness``/``may_support_binding``
/``validate_hop``) so the fixtures stay honest and self-documenting.
"""

import unittest

from gate3.mapping import (
    HOP_FRAME_TO_PROXY,
    HOP_PROXY_TO_TIMELINE,
    HOP_SOURCE_PTS_TO_FRAME,
    HOP_TIMELINE_TO_RENDERED,
    MappingArtifact,
    mapping_identity_address,
    validate_hop,
)
from gate3.relations import determine_relations

# Reconciliation FR-12: "otherwise record non-comparability/no determination".
NON_COMPARABILITY_TOKEN = "NO_DETERMINATION"


# --------------------------------------------------------------------------- fixtures


def _record(assertion_id, start, end, **coordinate_space):
    record = {"assertion_id": assertion_id, "start": start, "end": end}
    record.update(coordinate_space)
    return record


def source_pts(assertion_id, start, end, revision="revA", stream=0, time_base=(1, 90000)):
    return _record(
        assertion_id,
        start,
        end,
        source_revision_id=revision,
        stream_index=stream,
        time_domain="source_pts",
        time_base=time_base,
    )


def source_frame(assertion_id, start, end, revision="revA", stream=0, time_base=(1, 30000)):
    return _record(
        assertion_id,
        start,
        end,
        source_revision_id=revision,
        stream_index=stream,
        time_domain="source_frame",
        time_base=time_base,
    )


def typed_domain(assertion_id, start, end, time_domain, revision="revA", stream=0):
    """Same source/revision/stream on both sides; only the typed domain differs."""
    return _record(
        assertion_id,
        start,
        end,
        source_revision_id=revision,
        stream_index=stream,
        time_domain=time_domain,
        time_base=(1, 1000),
    )


def mapping_artifact(
    mapping_id,
    hop=HOP_FRAME_TO_PROXY,
    method="identity",
    params=None,
    validated_sample=(0, 1, 2),
    residual=0,
    reconstruction=False,
):
    """A real ``MappingArtifact`` with complete provenance (always passes ``__post_init__``).

    The declared ``digest`` is the artifact's re-derivable identity ADDRESS
    ``sha256(mapping_id)`` (Spec §11.1 / R-P18 form 2) rather than the opaque
    ``digest-<mapping_id>`` label the Gen-2 fixtures used to declare.
    """
    return MappingArtifact(
        mapping_id,
        "mapping_artifact",
        mapping_identity_address(mapping_id),
        ("parent-digest",),
        "RETAIN",
        "AVAILABLE",
        hop,
        method,
        {} if params is None else params,
        tuple(validated_sample),
        residual,
        "attempt-r5",
        reconstruction=reconstruction,
    )


def validated_mapping(mapping_id, hop=HOP_FRAME_TO_PROXY, sample=(0, 1, 2)):
    """FR-04-admissible (``exact``) mapping; asserts its own admissibility in-module."""
    artifact = mapping_artifact(
        mapping_id, hop=hop, method="identity", params={}, validated_sample=sample, residual=0
    )
    record = artifact.to_record()
    assert record["exactness"] in ("exact", "quantized"), record["exactness"]
    assert artifact.may_support_binding() is True
    assert validate_hop(artifact) in ("exact", "quantized")
    return record


def unverified_mapping(mapping_id, hop=HOP_FRAME_TO_PROXY):
    """FR-04-``unverified`` mapping that nevertheless satisfies the legacy four truthy fields.

    ``piecewise`` with empty ``params`` declares no transform, so no exact-rational eligibility
    can hold and no sampled round trip is measurable: T10 makes it ``unverified`` (design spec
    line 318) while ``residual=0`` is non-``None`` and ``validated_sample=(0, 1)`` is truthy —
    exactly the shape ``relations.py:26-34`` admits.
    """
    artifact = mapping_artifact(
        mapping_id, hop=hop, method="piecewise", params={}, validated_sample=(0, 1), residual=0
    )
    record = artifact.to_record()
    assert record["exactness"] == "unverified", record["exactness"]
    assert artifact.may_support_binding() is False
    assert validate_hop(artifact) == "unverified"
    assert record["reconstruction"] is False
    assert record["residual"] is not None
    assert record["validated_sample"]
    return record


# --------------------------------------------------------------------------- assertions


def relation_pairs(out):
    return [tuple(relation.get("subjects", ())) for relation in out.get("relations", [])]


def assert_no_relation_with(test, out, a_id, b_id, mapping_ref):
    """The mapping must not have licensed a Match relation between the incomparable subjects."""
    relations = out.get("relations") or []
    pairs = relation_pairs(out)
    test.assertNotIn(
        (a_id, b_id),
        pairs,
        "mapping {!r} licensed a Match relation between incomparable spaces {!r}/{!r}: {!r}".format(
            mapping_ref, a_id, b_id, relations
        ),
    )
    test.assertNotIn((b_id, a_id), pairs, "mapping licensed a reversed Match relation")
    test.assertEqual(
        [],
        relations,
        "inadmissible mapping {!r} produced relations {!r}".format(mapping_ref, relations),
    )
    test.assertNotEqual(
        "RELATIONS_RECORDED",
        out.get("determination"),
        "inadmissible mapping {!r} still reported RELATIONS_RECORDED".format(mapping_ref),
    )
    test.assertEqual(
        NON_COMPARABILITY_TOKEN,
        out.get("determination"),
        "no comparable space remained, so non-comparability must be recorded as {!r}".format(
            NON_COMPARABILITY_TOKEN
        ),
    )
    test.assertEqual(2, len(out.get("candidates", [])), "candidates must never be dropped")


def assert_licensed(test, out, a_id, b_id, mapping_ref, expected_relation):
    """A genuinely admissible mapping must still license the mapped relation (anti-over-rejection)."""
    test.assertEqual(
        [expected_relation],
        [relation.get("relation") for relation in out.get("relations", [])],
        "an admissible mapping {!r} was over-rejected: {!r}".format(mapping_ref, out),
    )
    relation = out["relations"][0]
    test.assertEqual([a_id, b_id], list(relation.get("subjects", [])))
    test.assertEqual("match_relation", relation.get("carrier"))
    proof = relation.get("coordinate_space")
    test.assertIsInstance(proof, dict, "mapped relation must cite its mapping proof")
    test.assertEqual(
        mapping_ref,
        proof.get("mapping_artifact_ref"),
        "mapped relation did not cite the admissible mapping",
    )
    return proof


class R5MappingAuthorityRegressions(unittest.TestCase):
    """BLOCKER-9: relation authority must consume the FR-04 mapping verdict and the hop."""

    # ------------------------------------------------- claim (a): FR-04-unverified mapping

    def test_a1_fr04_unverified_real_artifact_must_not_license_cross_space_duplicate(self):
        """(a) Two equal intervals in incomparable domains + an ``unverified`` real artifact.

        Without the mapping the pair is ``NO_DETERMINATION``; the artifact's computed status is
        ``unverified`` and ``may_support_binding()`` is ``False``, so FR-12 ("validated mapping")
        read with §6 ("FR-04 precedes FR-12") forbids the ``DUPLICATE``.
        """
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        self.assertEqual(
            NON_COMPARABILITY_TOKEN, determine_relations([a, b]).get("determination")
        )
        record = unverified_mapping("map-r5-a1")
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_a2_fr04_unverified_real_artifact_must_not_license_cross_space_overlap(self):
        """(a) Overlap variant: numeric overlap (0-10 vs 5-15) across incomparable domains."""
        a = source_pts("a", 0, 10, revision="revA", stream=0, time_base=(1, 90000))
        b = source_frame("b", 5, 15, revision="revB", stream=1, time_base=(1, 30000))
        record = unverified_mapping("map-r5-a2")
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_a3_fr04_unverified_artifact_from_artifact_object_must_not_license(self):
        """(a) The artifact *object* itself is at least as unverified as its record."""
        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        artifact = mapping_artifact(
            "map-r5-a3", method="piecewise", params={}, validated_sample=(0, 1), residual=0
        )
        self.assertFalse(artifact.may_support_binding())
        out = determine_relations([a, b], mappings=[artifact.to_record()])
        assert_no_relation_with(self, out, "a", "b", "map-r5-a3")

    # --------------------------------- claim (b): validated but non-connecting mapping

    def test_b1_validated_mapping_whose_domains_match_neither_record_must_not_license(self):
        """(b) The mapping names ``source_pts``/``source_frame``; the pair is proxy/timeline."""
        a = typed_domain("a", 0, 10, "proxy_time")
        b = typed_domain("b", 0, 10, "timeline_time")
        record = validated_mapping("map-r5-b1", hop=HOP_SOURCE_PTS_TO_FRAME)
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_b2_validated_mapping_touching_only_one_side_must_not_license(self):
        """(b) ``frame_to_proxy`` ends at ``proxy_time`` only; the pair is proxy/timeline.

        Touching one side is not connecting the two spaces.
        """
        a = typed_domain("a", 0, 10, "proxy_time")
        b = typed_domain("b", 0, 10, "timeline_time")
        record = validated_mapping("map-r5-b2", hop=HOP_FRAME_TO_PROXY)
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_b3_validated_mapping_cannot_bridge_same_domain_records(self):
        """(b) Both records are ``source_pts``; they differ only by source revision / stream.

        ``source_pts_to_frame`` relates ``source_pts`` to ``source_frame``; it does not relate
        ``revA`` to ``revB`` (nor stream 0 to stream 1). A hop-shaped mapping whose domain set is
        ``{source_pts, source_frame}`` cannot connect ``{source_pts, source_pts}``.
        """
        a = source_pts("a", 0, 10, revision="revA", stream=0)
        b = source_pts("b", 0, 10, revision="revB", stream=1)
        record = validated_mapping("map-r5-b3", hop=HOP_SOURCE_PTS_TO_FRAME)
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    # ------------------------------------------- claim (c): caller-authored records

    def test_c1_bare_caller_dict_with_four_truthy_fields_must_not_license(self):
        """(c) Exactly the four legacy truthy fields; no transform evidence, no provenance."""
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        bare = {
            "mapping_id": "caller-authored-r5-c1",
            "reconstruction": False,
            "residual": 0,
            "validated_sample": [7, 8],
        }
        out = determine_relations([a, b], mappings=[bare])
        assert_no_relation_with(self, out, "a", "b", bare["mapping_id"])

    def test_c2_forged_exactness_token_without_transform_evidence_must_not_license(self):
        """(c) FR-04 acceptance: a declared token is never authority.

        A caller dict that asserts ``exactness="exact"`` while declaring a transformless
        ``piecewise`` hop and carrying no provenance cannot manufacture admissibility.
        """
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        forged = {
            "mapping_id": "caller-authored-r5-c2",
            "reconstruction": False,
            "residual": 0,
            "validated_sample": [0, 1],
            "method": "piecewise",
            "params": {},
            "hop": HOP_FRAME_TO_PROXY,
            "exactness": "exact",
        }
        out = determine_relations([a, b], mappings=[forged])
        assert_no_relation_with(self, out, "a", "b", forged["mapping_id"])

    # ------------------------------------------------------- adversarial variants (R5)

    def test_v1_exact_mapping_with_declared_domains_matching_neither_record(self):
        """Adversarial: ``exact`` status and explicit ``from_domain``/``to_domain`` on the wrong pair."""
        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        record = validated_mapping("map-r5-v1", hop=HOP_TIMELINE_TO_RENDERED)
        record["from_domain"] = "timeline_time"
        record["to_domain"] = "rendered_output"
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_v2_correct_domains_but_unmeasurable_validated_sample(self):
        """Adversarial: domain-correct ``frame_to_proxy`` whose sample is truthy but unmeasurable.

        ``validated_sample=[0]`` is truthy (so ``_mapping_proof`` admits it) yet T10 cannot measure
        a round trip with fewer than two samples, so the hop is ``unverified``.
        """
        a = source_frame("a", 0, 10)
        b = typed_domain("b", 0, 10, "proxy_time")
        record = unverified_mapping("map-r5-v2", hop=HOP_FRAME_TO_PROXY)
        record["validated_sample"] = [0]
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_v3_mapping_object_attribute_api_returning_false_must_not_license(self):
        """Adversarial: a dict subclass exposing ``computed_exactness``/``may_support_binding``."""

        class Mimic(dict):
            @property
            def computed_exactness(self):
                return "unverified"

            def may_support_binding(self):
                return False

        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        mimic = Mimic(
            {
                "mapping_id": "map-r5-v3",
                "reconstruction": False,
                "residual": 0,
                "validated_sample": [1, 2],
            }
        )
        self.assertIsInstance(mimic, dict)
        self.assertFalse(mimic.may_support_binding())
        out = determine_relations([a, b], mappings=[mimic])
        assert_no_relation_with(self, out, "a", "b", "map-r5-v3")

    def test_v4_mapping_object_whose_may_support_binding_raises_must_fail_closed(self):
        """Adversarial: a raising ``may_support_binding()`` must fail closed, not crash."""

        class Raiser(dict):
            def may_support_binding(self):
                raise RuntimeError("may_support_binding() must be consulted and contained")

        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        raiser = Raiser(
            {
                "mapping_id": "map-r5-v4",
                "reconstruction": False,
                "residual": 0,
                "validated_sample": [1, 2],
            }
        )
        try:
            out = determine_relations([a, b], mappings=[raiser])
        except Exception as exc:  # noqa: BLE001 - the disposition must be deterministic
            self.fail(
                "mapping whose may_support_binding() raises crashed relation determination: "
                "{}({})".format(type(exc).__name__, exc)
            )
        assert_no_relation_with(self, out, "a", "b", "map-r5-v4")

    def test_v5_wrong_direction_hop_target_must_not_license(self):
        """Adversarial: pair is proxy→timeline, correct hop is ``proxy_to_timeline``.

        The supplied validated ``frame_to_proxy`` mapping has the wrong target end.
        """
        a = typed_domain("a", 0, 10, "proxy_time")
        b = typed_domain("b", 0, 10, "timeline_time")
        record = validated_mapping("map-r5-v5", hop=HOP_FRAME_TO_PROXY)
        out = determine_relations([a, b], mappings=[record])
        assert_no_relation_with(self, out, "a", "b", record["mapping_id"])

    def test_v6_type_confused_residual_and_sample_must_not_license(self):
        """Adversarial: ``residual=False`` (bool) and ``validated_sample="yes"`` (string).

        FR-04's data model rejects a bool residual and requires integer samples; both are truthy
        enough to pass the legacy four-field filter.
        """
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        confused = {
            "mapping_id": "map-r5-v6",
            "reconstruction": False,
            "residual": False,
            "validated_sample": "yes",
        }
        out = determine_relations([a, b], mappings=[confused])
        assert_no_relation_with(self, out, "a", "b", confused["mapping_id"])

    # --------------------------------------------------- positive controls (anti-over-rejection)

    def test_p1_validated_frame_to_proxy_mapping_still_licenses_mapped_duplicate(self):
        """Control: a genuinely validated ``frame_to_proxy`` bridging frame↔proxy must still match."""
        a = source_frame("a", 0, 10)
        b = typed_domain("b", 0, 10, "proxy_time")
        record = validated_mapping("map-r5-p1", hop=HOP_FRAME_TO_PROXY)
        out = determine_relations([a, b], mappings=[record])
        assert_licensed(self, out, "a", "b", record["mapping_id"], "DUPLICATE")

    def test_p2_validated_source_pts_to_frame_mapping_still_licenses(self):
        """Control: the ``source_pts_to_frame`` hop must remain admissible (no hardcoded hop)."""
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        record = validated_mapping("map-r5-p2", hop=HOP_SOURCE_PTS_TO_FRAME)
        out = determine_relations([a, b], mappings=[record])
        assert_licensed(self, out, "a", "b", record["mapping_id"], "DUPLICATE")

    def test_p3_validated_proxy_to_timeline_mapping_still_licenses(self):
        """Control: the ``proxy_to_timeline`` hop must remain admissible."""
        a = typed_domain("a", 0, 10, "proxy_time")
        b = typed_domain("b", 0, 10, "timeline_time")
        record = validated_mapping("map-r5-p3", hop=HOP_PROXY_TO_TIMELINE)
        out = determine_relations([a, b], mappings=[record])
        assert_licensed(self, out, "a", "b", record["mapping_id"], "DUPLICATE")

    def test_p4_same_space_duplicate_still_matches_with_string_proof(self):
        """Control: identical spaces need no mapping and still emit a DUPLICATE with a string proof."""
        a = source_pts("a", 0, 10)
        b = source_pts("b", 0, 10)
        out = determine_relations([a, b])
        self.assertEqual(["DUPLICATE"], [r.get("relation") for r in out.get("relations", [])])
        relation = out["relations"][0]
        self.assertEqual(["a", "b"], list(relation.get("subjects", [])))
        self.assertEqual("match_relation", relation.get("carrier"))
        proof = relation.get("coordinate_space")
        self.assertIsInstance(proof, str)
        self.assertTrue(proof.strip(), "same-space proof must name the shared space")
        self.assertEqual("RELATIONS_RECORDED", out.get("determination"))

    def test_p5_same_space_overlap_still_records_relations(self):
        """Control: same-space overlap (0-10 vs 5-15) still emits OVERLAP."""
        a = source_pts("a", 0, 10)
        b = source_pts("b", 5, 15)
        out = determine_relations([a, b])
        self.assertEqual(["OVERLAP"], [r.get("relation") for r in out.get("relations", [])])
        self.assertEqual("RELATIONS_RECORDED", out.get("determination"))

    def test_p6_legacy_records_without_coordinate_metadata_still_relation(self):
        """Control: metadata-absent callers keep the single legacy comparable space."""
        a = {"assertion_id": "a", "start": 0, "end": 10}
        b = {"assertion_id": "b", "start": 5, "end": 15}
        out = determine_relations([a, b])
        self.assertEqual(["OVERLAP"], [r.get("relation") for r in out.get("relations", [])])
        self.assertEqual("legacy", out["relations"][0].get("coordinate_space"))

    def test_p7_reconstruction_mapping_never_licenses(self):
        """Control: a ``reconstruction=True`` artifact is already refused (the one real check)."""
        a = source_pts("a", 0, 10, revision="revA")
        b = source_frame("b", 0, 10, revision="revB")
        artifact = mapping_artifact(
            "map-r5-p7", hop=HOP_FRAME_TO_PROXY, validated_sample=(0, 1, 2), residual=0,
            reconstruction=True,
        )
        self.assertEqual("exact", artifact.to_record()["exactness"])
        self.assertFalse(artifact.may_support_binding())
        out = determine_relations([a, b], mappings=[artifact.to_record()])
        assert_no_relation_with(self, out, "a", "b", "map-r5-p7")


if __name__ == "__main__":
    unittest.main()

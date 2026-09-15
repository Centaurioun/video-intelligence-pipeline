"""FR-12 (MAJOR) RED — typed Match comparability.

Authority: ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4 FR-12.
Required result: "overlap/duplicate relations require same attributable coordinate space or
validated mapping."
Acceptance: "numerically equal incompatible-domain intervals cannot become Match relations
without proof."

Candidate-A defect at the base SHA (``src/gate3/relations.py:1-9``): ``determine_relations``
compares raw ``a["start"]``/``a["end"]`` numbers and emits ``{"relation", "subjects", "carrier"}``
without ever reading ``source_revision_id``, ``stream_index``, ``time_domain`` or any time base.
Numerically equal or overlapping intervals from incompatible coordinate spaces therefore become
``DUPLICATE``/``OVERLAP`` Match relations with no proof.

INTERFACE_ASSUMED by this RED module (see memo §9) — the GREEN lane must honour it:

1. ``determine_relations(records, mappings=None)`` keeps its current positional ``records``
   argument and gains an optional keyword-only-compatible ``mappings`` iterable of *validated*
   mapping-artifact records (``gate3.mapping.MappingArtifact.to_record()`` shape or an equivalent
   plain mapping with ``residual``/``validated_sample``/``reconstruction``). Omitting ``mappings``
   must not break existing callers (``tests/gate3/test_relations.py`` passes no coordinate metadata
   and must keep passing).
2. A relation record keeps its load-bearing ``relation`` token (``"DUPLICATE"``/``"OVERLAP"``) and
   its ``subjects`` list, and additionally carries a ``coordinate_space`` proof field that is
   either (a) a non-empty string naming the single attributable coordinate space shared by both
   subjects, or (b) a mapping: a dict carrying a non-empty ``mapping_artifact_ref`` that is not the
   empty string/``None``.
3. Cross-space comparison is permitted only by a mapping artifact that is *validated*: it must be
   referenced by the record and must carry ``reconstruction`` false, a non-``None`` ``residual``
   and a non-empty ``validated_sample`` (the current public admissibility surface of
   ``gate3.mapping`` — ``may_support_binding``/``validate_hop``).
4. The determination token for a pair that produces no comparable Match relation is
   ``"NO_DETERMINATION"`` (the reconciliation's "record non-comparability/no determination"),
   never ``"RELATIONS_RECORDED"``.
"""

import unittest

from gate3.mapping import (
    HOP_FRAME_TO_PROXY,
    HOP_SOURCE_PTS_TO_FRAME,
    MappingArtifact,
    mapping_evidence_digest,
    mapping_identity_address,
)
from gate3.relations import determine_relations

# Observed upstream vocabulary under which a different domain may be bridged with proof.
COMPARABILITY_ALLOWED = ("DUPLICATE", "OVERLAP")

# Reconciliation FR-12: "otherwise record non-comparability/no determination".
NON_COMPARABILITY_TOKEN = "NO_DETERMINATION"


def _record(assertion_id, start, end, **coordinate_space):
    """Synthetic interval assertion; coordinate-space keys are the FR-12 comparability surface.

    The metadata vocabulary follows the contract's typed-domain invariant (AGENTS.md §7):
    source identity/revision, selected stream, typed coordinate domain and time base.
    """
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


def proxy_or_timeline(assertion_id, start, end, time_domain):
    """Same source/revision/stream on both sides; only the typed domain differs."""
    return _record(
        assertion_id,
        start,
        end,
        source_revision_id="revA",
        stream_index=0,
        time_domain=time_domain,
        time_base=(1, 1000),
    )


def validated_artifact(mapping_id="map-frames-to-proxy", hop=HOP_FRAME_TO_PROXY):
    """A validated mapping ARTIFACT object: residual 0, validated samples, not a reconstruction.

    Re-shaped under Spec §11 (Task 9): the control now exercises the artifact path, and the
    artifact's declared ``digest`` IS its recomputed evidence digest (Spec §15.2/§15.4 — one
    digest, not two), so the record below is an admissible attributable artifact rather than a
    scalar mapping dict.

    The provisional placeholder digest is the artifact's re-derivable identity ADDRESS
    ``sha256(mapping_id)`` (Spec §11.1), not an opaque ``digest-<mapping_id>`` label (R-P18).
    """
    provisional = MappingArtifact(
        mapping_id,
        "mapping_artifact",
        mapping_identity_address(mapping_id),
        ("parent-digest",),
        "RETAIN",
        "AVAILABLE",
        hop,
        "affine",
        {},
        (0, 1),
        0,
        "attempt-fr12",
    )
    return MappingArtifact(
        mapping_id,
        "mapping_artifact",
        mapping_evidence_digest(provisional),
        ("parent-digest",),
        "RETAIN",
        "AVAILABLE",
        hop,
        "affine",
        {},
        (0, 1),
        0,
        "attempt-fr12",
    )


def validated_mapping(mapping_id="map-frames-to-proxy", hop=HOP_FRAME_TO_PROXY):
    """The artifact RECORD view of :func:`validated_artifact` (same identity, same evidence)."""
    return validated_artifact(mapping_id, hop).to_record()


def pre_remediation_scalar_mapping(mapping_id="map-frames-to-proxy", hop=HOP_FRAME_TO_PROXY):
    """The pre-remediation hand-written scalar mapping dict (the GEN2-BLK-3 admission surface).

    It carries the transform scalars ``_mapping_proof`` used to read and nothing that resolves to
    a mapping artifact: no ``artifact_type``, no ``parents``, no ``producer_attempt_id``, no
    ``retention``/``availability`` and no digest that names the artifact.  Retained as a live
    negative regression (never deleted, never weakened).
    """
    return {
        "mapping_id": mapping_id,
        "hop": hop,
        "method": "affine",
        "params": {},
        "validated_sample": [0, 1],
        "residual": 0,
        "reconstruction": False,
    }


def unvalidated_mapping(mapping_id="map-unvalidated"):
    """Same artifact shape but with no validated round-trip evidence (residual None, empty sample).

    Its declared ``digest`` is the re-derivable identity address ``sha256(mapping_id)``
    (Spec §11.1 / R-P18 form 2), so this control isolates the T10 refusal: identity resolves,
    the recomputed status does not.
    """
    return MappingArtifact(
        mapping_id,
        "mapping_artifact",
        mapping_identity_address(mapping_id),
        ("parent-digest",),
        "RETAIN",
        "AVAILABLE",
        HOP_FRAME_TO_PROXY,
        "affine",
        {},
        (),
        None,
        "attempt-fr12",
    ).to_record()


def relation_pairs(out):
    return [tuple(relation.get("subjects", ())) for relation in out.get("relations", [])]


def assert_no_match(test, out, a_id, b_id):
    """No Match relation may be emitted between incomparable subjects."""
    pairs = relation_pairs(out)
    test.assertEqual(
        [],
        out.get("relations"),
        "incomparable coordinate spaces {!r}/{!r} became Match relations: {!r}".format(
            a_id, b_id, out.get("relations")
        ),
    )
    test.assertNotIn((a_id, b_id), pairs, "incomparable pair became a Match relation")
    test.assertNotIn((b_id, a_id), pairs, "incomparable pair became a Match relation")
    test.assertNotEqual(
        "RELATIONS_RECORDED",
        out.get("determination"),
        "non-comparable records still reported RELATIONS_RECORDED",
    )
    test.assertEqual(
        NON_COMPARABILITY_TOKEN,
        out.get("determination"),
        "non-comparability must be recorded as {!r}".format(NON_COMPARABILITY_TOKEN),
    )


def assert_relation_proof(test, relation, expected_domain_ref=None):
    """Every Match relation must carry its comparable-coordinate-space or validated-mapping proof."""
    test.assertIn("coordinate_space", relation, "relation carries no coordinate-space/mapping proof")
    proof = relation["coordinate_space"]
    if isinstance(proof, str):
        test.assertTrue(proof.strip(), "coordinate_space proof is an empty string")
        if expected_domain_ref is not None:
            test.assertEqual(
                expected_domain_ref, proof, "coordinate_space does not name the shared space"
            )
        return proof
    test.assertIsInstance(proof, dict, "coordinate_space proof must be a string or a mapping dict")
    test.assertTrue(proof, "coordinate_space mapping proof is empty")
    ref = proof.get("mapping_artifact_ref")
    test.assertTrue(
        isinstance(ref, str) and ref.strip(),
        "mapping proof must carry a non-empty mapping_artifact_ref",
    )
    if expected_domain_ref is not None:
        test.assertEqual(expected_domain_ref, ref, "relation did not cite the supplied mapping")
    return proof


class Fr12MatchComparability(unittest.TestCase):
    # --- required RED: numerically equal intervals across incompatible coordinate spaces ---

    def test_a_equal_intervals_from_different_source_revisions_do_not_match(self):
        """12a — equal numbers, revA vs revB, nothing else in common."""
        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        assert_no_match(self, determine_relations([a, b]), "a", "b")

    def test_b_equal_intervals_from_different_streams_do_not_match(self):
        """12b — equal numbers, same revision, stream 0 vs stream 1."""
        a = source_pts("a", 0, 10, stream=0)
        b = source_pts("b", 0, 10, stream=1)
        assert_no_match(self, determine_relations([a, b]), "a", "b")

    def test_c_equal_intervals_in_different_source_coordinate_domains_do_not_match(self):
        """12c — equal numbers, same revision/stream, ``source_pts`` vs ``source_frame``."""
        a = source_pts("a", 0, 10)
        b = source_frame("b", 0, 10)
        assert_no_match(self, determine_relations([a, b]), "a", "b")

    def test_d_equal_intervals_in_different_mapped_domains_do_not_match_without_mapping(self):
        """12d — equal numbers, same revision/stream, ``proxy_time`` vs ``timeline_time``, no mapping."""
        a = proxy_or_timeline("a", 0, 10, "proxy_time")
        b = proxy_or_timeline("b", 0, 10, "timeline_time")
        assert_no_match(self, determine_relations([a, b]), "a", "b")

    def test_e_equal_intervals_with_different_time_bases_do_not_match(self):
        """12e — equal numbers, same revision/stream/domain, 1/90000 vs 1/30000.

        Equal raw ticks in different time bases are different times (T4/T11: exact rational
        arithmetic over typed coordinate domains).
        """
        a = source_pts("a", 0, 10, time_base=(1, 90000))
        b = source_pts("b", 0, 10, time_base=(1, 30000))
        assert_no_match(self, determine_relations([a, b]), "a", "b")

    def test_f_overlapping_intervals_from_incompatible_spaces_do_not_match(self):
        """12f — numeric overlap (0-10 vs 5-15) across revision/stream/domain/time base."""
        a = source_pts("a", 0, 10, revision="revA", stream=0, time_base=(1, 90000))
        b = source_frame("b", 5, 15, revision="revB", stream=1, time_base=(1, 30000))
        out = determine_relations([a, b])
        assert_no_match(self, out, "a", "b")
        self.assertNotIn("OVERLAP", [r.get("relation") for r in out.get("relations", [])])

    def test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match(self):
        """12g — the same cross-domain pair plus an artifact with no validated round-trip evidence.

        Guard against satisfying FR-12 by merely accepting any supplied mapping object: a mapping
        whose residual is ``None`` and whose ``validated_sample`` is empty proves nothing
        (contract FR-04 / reconciliation FR-12 "validated mapping").
        """
        a = proxy_or_timeline("a", 0, 10, "proxy_time")
        b = proxy_or_timeline("b", 0, 10, "timeline_time")
        mappings = [unvalidated_mapping()]
        assert_no_match(self, determine_relations([a, b], mappings=mappings), "a", "b")

    def test_h_incomparable_records_report_no_determination(self):
        """12h — the pair from 12a must not be reported as ``RELATIONS_RECORDED``."""
        a = source_pts("a", 0, 10, revision="revA")
        b = source_pts("b", 0, 10, revision="revB")
        out = determine_relations([a, b])
        self.assertEqual(
            NON_COMPARABILITY_TOKEN,
            out.get("determination"),
            "records with no shared attributable coordinate space must record non-comparability, "
            "not claim relations were recorded",
        )
        self.assertEqual(2, len(out.get("candidates", [])), "candidates must never be dropped")

    # --- positive controls (must be green before AND after GREEN) ---

    def test_i_validated_mapping_permits_a_genuinely_mapped_match(self):
        """12i — anti-over-rejection control: different domains CONNECTED by a validated mapping may match.

        ``source_frame`` 0-10 and ``proxy_time`` 0-10 are genuinely different domains; the validated
        ``frame_to_proxy`` artifact licenses the comparability, and the relation must cite it.

        Re-shaped under Spec §11: a scalar mapping dict never authorized comparability; the control
        now exercises the artifact path AND retains the dict form as a negative regression.
        """
        a = source_frame("a", 0, 10)
        b = proxy_or_timeline("b", 0, 10, "proxy_time")
        artifact = validated_artifact()
        mapping = validated_mapping()
        out = determine_relations([a, b], mappings=[artifact])
        self.assertEqual(
            ["DUPLICATE"],
            [r.get("relation") for r in out.get("relations", [])],
            "a validated mapping must permit a mapped DUPLICATE, not be over-rejected",
        )
        relation = out["relations"][0]
        self.assertEqual(["a", "b"], list(relation.get("subjects", [])))
        self.assertEqual("match_relation", relation.get("carrier"))
        assert_relation_proof(self, relation, expected_domain_ref=mapping["mapping_id"])
        # Added negative regression: the pre-remediation scalar mapping dict is refused, so the
        # comparability above is licensed by the ARTIFACT rather than by caller-authored scalars.
        self.assertEqual(
            NON_COMPARABILITY_TOKEN,
            determine_relations(
                [a, b], mappings=[pre_remediation_scalar_mapping()]
            ).get("determination"),
            "a pre-remediation scalar mapping dict must no longer authorize comparability",
        )

    def test_j_same_coordinate_space_duplicate_still_matches_and_carries_proof(self):
        """12j — same revision/stream/domain/time base, equal numbers ⇒ DUPLICATE + proof."""
        a = source_pts("a", 0, 10)
        b = source_pts("b", 0, 10)
        out = determine_relations([a, b])
        self.assertEqual(["DUPLICATE"], [r.get("relation") for r in out.get("relations", [])])
        relation = out["relations"][0]
        self.assertEqual(["a", "b"], list(relation.get("subjects", [])))
        self.assertEqual("match_relation", relation.get("carrier"))
        assert_relation_proof(self, relation)

    def test_k_same_coordinate_space_overlap_still_matches(self):
        """12k — same coordinate space, 0-10 vs 5-15 ⇒ OVERLAP (guards over-rejection)."""
        a = source_pts("a", 0, 10)
        b = source_pts("b", 5, 15)
        out = determine_relations([a, b])
        self.assertEqual(["OVERLAP"], [r.get("relation") for r in out.get("relations", [])])
        self.assertEqual("RELATIONS_RECORDED", out.get("determination"))
        self.assertEqual(2, len(out.get("candidates", [])), "candidates must never be dropped")

    def test_l_same_space_adjacent_intervals_remain_none_detected(self):
        """12l — half-open adjacency [0,10) / [10,20) in one space is not a relation (T1)."""
        a = source_pts("a", 0, 10)
        b = source_pts("b", 10, 20)
        out = determine_relations([a, b])
        self.assertEqual([], out.get("relations"))
        self.assertNotEqual("RELATIONS_RECORDED", out.get("determination"))


if __name__ == "__main__":
    unittest.main()

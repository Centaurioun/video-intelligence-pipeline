"""FR-05 R-09.d.3 RED module — optional ``invocation_provenance.rank`` / ``.score``.

Lane W3-fr05-ingress (kind = GREEN; the sub-task is RED-first by root ruling R-09.d.3).
Exact base SHA at authoring time: ``f9580b429ff43fe9e44f969ca086062a9e3cd810``.

Authority read (verbatim locations):
- Appendix A.1, ``docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7824-7831``:
  ``invocation_provenance`` is a closed object (``additionalProperties:false``) whose ``required``
  is exactly ``["method_kind","tool","derivation","config_digest"]`` and which additionally
  DECLARES the optional ``rank`` (``{"type":["integer","null"]}``) and ``score``
  (``{"type":["number","null"]}``). The W1-integrated ``schemas/gate3/ingress_candidate.json``
  now carries those two optional properties verbatim.
- Design §6, ``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`` (lines
  ~360-399): provider rank/score are demoted to invocation-scoped provenance only.
- Root ruling ``R-09.d.3``
  (``docs/agent-runs/.../root/R-09-dispositions-r05-r11-r12-r14.md:95-112``): ``_valid_provenance``
  must require the four mandatory members and ADMIT the optional ``rank``/``score``;
  ``_recorded_provenance`` must carry ``rank``/``score`` through so the A.1 record can express the
  demotion. An observed RED is mandatory before implementation.

Observed defect at the base SHA: ``src/gate3/ingress.py:34`` compares
``set(p)==set(INVOCATION_PROVENANCE_SHAPE)`` (exact set equality), so an A.1-conformant
provenance carrying ``rank``/``score`` is judged invalid; and ``src/gate3/ingress.py:28-31``
(``_recorded_provenance``) never emits ``rank``/``score``, so design §6's demotion cannot be
expressed in the emitted A.1 record.

Case classes:
- ``RED:``   must be observed FAILING at the base SHA for the reason above.
- ``GUARD:`` already passing at the base SHA; locked so GREEN cannot loosen or regress it.

No production code, schema, or pre-existing test is modified by this authoring step.
"""
from __future__ import annotations

import unittest

from gate3.ingress import (
    INVOCATION_PROVENANCE_SHAPE,
    _recorded_provenance,
    _valid_provenance,
    validate_candidate,
)

# Honest A.1-shaped candidate: semantic domain, no exactness claim -> no reject/downgrade reason.
BASE_A1 = {
    "assertion_id": "a",
    "source_revision_id": "r",
    "interval_id": "i",
    "stream_index": 0,
    "time_domain": "semantic_seconds",
    "origin_description": "x",
    "start": 1,
    "end": 2,
    "endpoint_semantics": "half_open",
    "evidence_assertion_refs": [],
    "producer_attempt_id": "p",
    "evidence_class": "VISUALLY_OBSERVED",
    "producer_kind": "model",
    "invocation_ref": "v",
    "precision": "semantic-window",
    "uncertainty": "unknown",
    "assertion_status": "ACTIVE",
    "refinement_eligibility": "NOT_ELIGIBLE",
}

# A.1 lines 7826-7831: the four mandatory members plus the two optional ones.
MANDATORY_PROVENANCE = {
    "method_kind": "deterministic",
    "tool": "twelvelabs",
    "derivation": "provider_rank",
    "config_digest": "cd1",
}

RAW_METHOD = {
    "method_kind": "model_scored",
    "tool": "provider-x",
    "derivation": "provider_rank",
    "config_digest": "cfg-method",
}


class FR05InvocationProvenance(unittest.TestCase):
    """R-09.d.3: optional rank/score must be admitted and carried through."""

    # -------------------------------------------------------------------- RED
    def test_r1_valid_provenance_admits_optional_rank_and_score(self):
        """RED: exact set equality judges an A.1-conformant rank/score provenance invalid.

        Observed at base: ``_valid_provenance`` returns ``False`` for every shape below because
        ``set(p) != set(INVOCATION_PROVENANCE_SHAPE)`` (``src/gate3/ingress.py:34``). Expected:
        ``True`` for A.1-conformant combinations of the optional ``rank``/``score``, including
        A.1's legal ``null`` form.
        """
        conformant = (
            {"rank": 1, "score": 0.9},
            {"rank": 1},
            {"score": 0.9},
            {"rank": None, "score": None},
            {"rank": 0, "score": 0},
        )
        for optional in conformant:
            with self.subTest(optional=optional):
                self.assertTrue(
                    _valid_provenance(dict(MANDATORY_PROVENANCE, **optional)),
                    "A.1 (plan:7830-7831) declares invocation_provenance.rank/score as OPTIONAL "
                    "members of a closed object; _valid_provenance must admit them (optional=%r)"
                    % (optional,),
                )

    def test_r2_recorded_provenance_carries_rank_and_score_through(self):
        """RED: ``_recorded_provenance`` drops the demotion participants.

        Observed at base: the normalized provenance carries only the four mandatory keys, so
        ``rank``/``score`` are silently discarded and design §6's demotion cannot be expressed in
        the A.1 record. Expected: they are carried through.
        """
        raw = dict(BASE_A1, method=dict(RAW_METHOD), rank=3, score=0.75)
        recorded = _recorded_provenance(raw)
        self.assertIsInstance(recorded, dict)
        self.assertEqual(recorded.get("rank"), 3,
                         "a provider rank must be carried into invocation-scoped provenance")
        self.assertEqual(recorded.get("score"), 0.75,
                         "a provider score must be carried into invocation-scoped provenance")

    def test_r3_rank_score_demotion_is_expressed_in_the_admitted_record(self):
        """RED: the end-to-end demotion cannot reach the emitted A.1 record.

        Observed at base: ``DOWNGRADED`` with
        ``RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE``, but
        ``record["invocation_provenance"]`` has no ``rank``/``score``. Expected: the record
        expresses the demotion while still validating against A.1.
        """
        out = validate_candidate(dict(BASE_A1, method=dict(RAW_METHOD), rank=2, score=0.5))
        self.assertEqual(out["disposition"], "DOWNGRADED", out)
        self.assertIn("RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE", out["downgrades"])
        provenance = out["record"]["invocation_provenance"]
        self.assertEqual(provenance.get("rank"), 2)
        self.assertEqual(provenance.get("score"), 0.5)

    # ------------------------------------------------------------------ GUARD
    def test_g1_mandatory_shape_is_unchanged_and_still_valid(self):
        """GUARD: the four mandatory members remain exactly the frozen A.1 required set."""
        self.assertEqual(
            tuple(INVOCATION_PROVENANCE_SHAPE),
            ("method_kind", "tool", "derivation", "config_digest"),
            "the mandatory provenance member set must not grow to make room for rank/score",
        )
        self.assertTrue(_valid_provenance(dict(MANDATORY_PROVENANCE)))

    def test_g2_a1_conformant_top_level_provenance_with_rank_score_is_admitted(self):
        """GUARD: an A.1-conformant rank/score provenance stays ADMITTED and is carried verbatim.

        Observed at base: ``ADMITTED`` (the top-level value is copied through without validation).
        After the FR-05 top-level provenance guard it must still be ``ADMITTED`` -- that is the
        combined behaviour R-09.d.3 requires. This is an ALREADY_PASSES lock, not a RED.
        """
        supplied = dict(MANDATORY_PROVENANCE, rank=1, score=0.9)
        out = validate_candidate(dict(BASE_A1, invocation_provenance=supplied))
        self.assertEqual(out["disposition"], "ADMITTED", out)
        self.assertEqual(out["reason_codes"], [])
        recorded = out["record"]["invocation_provenance"]
        self.assertEqual(recorded.get("rank"), 1)
        self.assertEqual(recorded.get("score"), 0.9)

    def test_g3_valid_provenance_rejects_non_conformant_shapes(self):
        """GUARD: admitting the optionals must not turn ``_valid_provenance`` into anything-goes."""
        non_conformant = (
            {},
            [],
            None,
            {"method_kind": "deterministic", "tool": "t", "derivation": "d"},
            {"method_kind": "bogus", "tool": "t", "derivation": "d", "config_digest": "c"},
            {"method_kind": "deterministic", "tool": None, "derivation": "d", "config_digest": "c"},
            {"method_kind": "deterministic", "tool": "", "derivation": "d", "config_digest": "c"},
            {"method_kind": "deterministic", "tool": "t", "derivation": "d", "config_digest": "c",
             "unknown_extra": 1},
        )
        for provenance in non_conformant:
            with self.subTest(provenance=provenance):
                self.assertFalse(
                    _valid_provenance(provenance),
                    "non-A.1-conformant provenance must stay invalid: %r" % (provenance,),
                )

    def test_g4_valid_provenance_rejects_a1_invalid_rank_score_types(self):
        """GUARD: A.1 types rank ``integer|null`` and score ``number|null`` (bool is not an integer).

        Observed at base: all ``False`` by exact set equality. Locked so the fix admits the legal
        optional members without admitting A.1-invalid values into the emitted record.
        """
        invalid = (
            {"rank": "1"},
            {"rank": True},
            {"rank": 1.5},
            {"score": "0.9"},
            {"score": True},
            {"rank": [], "score": {}},
        )
        for optional in invalid:
            with self.subTest(optional=optional):
                self.assertFalse(
                    _valid_provenance(dict(MANDATORY_PROVENANCE, **optional)),
                    "A.1 declares rank integer|null and score number|null; invalid shape %r must "
                    "not be admitted" % (optional,),
                )


if __name__ == "__main__":
    unittest.main()

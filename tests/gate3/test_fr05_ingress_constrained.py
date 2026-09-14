"""FR-05 RED module — ingress constrained fields and observation-group idempotency.

Lane R05-fr05-ingress-constrained (kind = RED, tests only).
Exact base SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331.

Authority read (verbatim locations):
- ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:78-82`` (FR-05):
  "include Stage-attempt idempotency identity in observation grouping; malformed
  scalar/container forms reject deterministically without exceptions" /
  "original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce
  deterministic dispositions and never ``TypeError``".
- ``.../reference/FINAL_RECONCILIATION.79b8b526.md:229-239`` (FR-05 root defect /
  remedy / acceptance) and ``:381-382`` (M-8 battery TEST_ONLY; B validator REJECT).
- ``docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7781-7843``
  (Appendix A.1 — the frozen normative ingress shape; ``invocation_provenance`` is a
  closed object requiring ``method_kind``/``tool``/``derivation``/``config_digest``).
- ``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:360-399``
  (§6 ingress model; the group key is "bound to the canonical Stage-attempt
  idempotency key"; reject-before-downgrade; original claim retained).
- ``docs/architecture/CANONICAL_CONTRACTS.md:153-154`` — "The logical idempotency key
  is separate from the attempt ID and content digests."
- ``schemas/gate3/run_manifest.json`` — ``attempt_id`` and ``idempotency_key`` are
  both required, separate string fields; the canonical logical Stage-attempt identity
  is the run manifest's ``idempotency_key``.

Test-case classes, by the authority-derived expectation:
- ``RED:``   must be observed FAILING at the base SHA for the intended reason.
- ``GUARD:`` expected ALREADY_PASSING at the base SHA; locked so GREEN cannot regress it.

Candidate-B M-8 mutation inputs are TEST_ONLY (contract §5, line 154): they are used
as test inputs only and create no second authority path. No production code, schema,
or existing test is modified by this lane.
"""
from __future__ import annotations

import copy
import json
import pathlib
import unittest

from gate3.ingress import observation_group_key, validate_candidate

# Honest A.1-shaped candidate: every A1_REQUIRED_FIELDS key, canonical values,
# semantic domain with no exactness claim -> no reject and no downgrade reason.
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

# Same honest candidate plus the four group-key participants, so the observation
# group key is exercised on a fully admitted record.
GROUP_BASE = dict(BASE_A1, config_digest="cfg-1", input_coverage=["digest-a", "digest-b"])

# Canonical M-8 mutation battery (TEST_ONLY input) expressed in A's canonical input
# spelling: A records provenance under ``method`` and emits ``invocation_provenance``.
M8_MUTATIONS = (
    ({"method": {"method_kind": "bogus", "tool": "t", "derivation": "d", "config_digest": "c"}},
     "INVOCATION_PROVENANCE_INVALID"),
    ({"provider_status": None}, "PROVIDER_STATUS_OUTSIDE_CANONICAL_SET"),
    ({"method": {}}, "INVOCATION_PROVENANCE_INVALID"),
    ({"evidence_assertion_refs": [1, 2]}, "EVIDENCE_ASSERTION_REFS_NOT_STRING_LIST"),
    ({"start": "1"}, "INTERVAL_ENDPOINTS_NOT_INTEGERS"),
    ({"end": "2"}, "INTERVAL_ENDPOINTS_NOT_INTEGERS"),
    ({"config_digest": 123}, "CONFIG_DIGEST_NOT_STRING"),
)

RUN_MANIFEST_SCHEMA = pathlib.Path("schemas/gate3/run_manifest.json")


class FR05IngressConstrained(unittest.TestCase):
    """FR-05: deterministic malformed-input dispositions and Stage-attempt grouping."""

    # ------------------------------------------------------------------ helpers
    def _call(self, raw, **kwargs):
        """Call ``validate_candidate`` and fail with the observed escape.

        FR-05 requires a deterministic disposition and forbids ``TypeError`` (and any
        other exception) from escaping the validator.
        """
        try:
            return validate_candidate(raw, **kwargs)
        except Exception as exc:  # noqa: BLE001 - any escaping exception is the defect
            self.fail(
                "validate_candidate raised %s: %s -- FR-05 forbids any exception "
                "escaping the validator; it must return a deterministic disposition "
                "(input=%r, kwargs=%r)" % (type(exc).__name__, exc, raw, kwargs)
            )

    def _group_key(self, raw, **kwargs):
        out = self._call(raw, **kwargs)
        self.assertEqual(out["disposition"], "ADMITTED", out)
        self.assertIsInstance(out["record"], dict)
        return out["record"]["observation_group_key"]

    # -------------------------------------------------------------------- RED
    def test_r1_invocation_ref_malformed_container_rejects_without_exception(self):
        """RED: ``invocation_ref`` has no type guard anywhere in ``src/gate3/ingress.py``.

        Observed at base: the non-string value reaches
        ``observation_group_key``'s ``"|".join`` (ingress.py:25) and escapes as
        ``TypeError: sequence item 1: expected str instance, <type> found``.
        Expected: deterministic ``REJECTED`` with an ``invocation_ref``-specific
        reason code, never an exception.
        """
        malformed = (
            ["v"], {"k": "v"}, {"v"}, ("v",), b"v", frozenset(["v"]),
            object(), 1j, range(2),
        )
        for value in malformed:
            with self.subTest(invocation_ref=repr(value)):
                out = self._call(dict(BASE_A1, invocation_ref=value))
                self.assertEqual(out["disposition"], "REJECTED", out)
                self.assertTrue(
                    any("INVOCATION_REF" in code for code in out["reason_codes"]),
                    "expected an invocation_ref-specific reason code, got %r"
                    % (out["reason_codes"],),
                )

    def test_r2_observation_group_key_helper_never_raises_for_malformed_participants(self):
        """RED: the module-level ``observation_group_key`` helper must be total.

        Observed at base (all raise ``TypeError`` from ``"|".join``/``sorted``):
        non-string ``invocation_ref`` containers, ``None`` participants, and mixed
        ``input_digests``. Expected: a ``str`` digest, never an exception.
        """
        malformed_calls = (
            dict(producer_kind="model", invocation_ref=["v"], config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref={"k": "v"}, config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref={"v"}, config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref=("v",), config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref=b"v", config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref=None, config_digest="c", input_digests=[]),
            dict(producer_kind="model", invocation_ref="v", config_digest=None, input_digests=[]),
            dict(producer_kind="model", invocation_ref="v", config_digest="c", input_digests=["a", 1]),
        )
        for call in malformed_calls:
            with self.subTest(**call):
                try:
                    key = observation_group_key(**call)
                except Exception as exc:  # noqa: BLE001 - any escape is the defect
                    self.fail(
                        "observation_group_key raised %s: %s -- the helper must return a "
                        "deterministic digest and never raise (call=%r)"
                        % (type(exc).__name__, exc, call)
                    )
                self.assertIsInstance(key, str)

    def test_r3_observation_group_key_helper_accepts_stage_idempotency_identity(self):
        """RED: the logical Stage-attempt idempotency identity is not an input at all.

        Observed at base: ``observation_group_key(..., stage_idempotency_key=...)``
        raises ``TypeError: observation_group_key() got an unexpected keyword argument``.
        Expected: a keyword-only identity input that changes the derived digest
        (design §6: the group key is "bound to the canonical Stage-attempt idempotency
        key"; controller ruling: supplied as a keyword parameter, not a record field).
        """
        baseline = observation_group_key("model", "inv", "cfg", [])
        self.assertIsInstance(baseline, str)

        def _helper(identity):
            try:
                return observation_group_key(
                    "model", "inv", "cfg", [], stage_idempotency_key=identity
                )
            except Exception as exc:  # noqa: BLE001 - the missing input is the defect
                self.fail(
                    "observation_group_key raised %s: %s -- the logical Stage-attempt "
                    "idempotency identity must be an accepted keyword input "
                    "(identity=%r)" % (type(exc).__name__, exc, identity)
                )

        first = _helper("IDEM-stage-1")
        second = _helper("IDEM-stage-2")
        self.assertIsInstance(first, str)
        self.assertIsInstance(second, str)
        self.assertNotEqual(first, second, "distinct Stage-attempt identities must not collide")
        self.assertNotEqual(first, baseline, "an explicit identity must change the digest")

    def test_r4_distinct_logical_stage_idempotency_yields_distinct_group_keys(self):
        """RED: distinct logical Stage-attempt identities must yield distinct group keys.

        Observed at base: ``validate_candidate`` has no way to accept the identity
        (``TypeError: validate_candidate() got an unexpected keyword argument``), and
        two records differing only in ``producer_attempt_id`` collapse to ONE key
        (``4806a6ff...fdc78``). Expected: distinct logical identities -> distinct keys.
        """
        raw = dict(GROUP_BASE)
        one = self._call(dict(raw, producer_attempt_id="attempt-1"),
                         stage_idempotency_key="IDEM-stage-1")
        two = self._call(dict(raw, producer_attempt_id="attempt-2"),
                         stage_idempotency_key="IDEM-stage-2")
        self.assertEqual(one["disposition"], "ADMITTED", one)
        self.assertEqual(two["disposition"], "ADMITTED", two)
        self.assertNotEqual(
            one["record"]["observation_group_key"],
            two["record"]["observation_group_key"],
            "different logical Stage-attempt idempotency identities must not share a group",
        )

    def test_r5_genuine_retry_shares_logical_stage_idempotency_and_collapses(self):
        """RED: a genuine retry of the SAME logical stage identity must collapse to one group.

        A retry is a new attempt with the same logical idempotency key
        (``CANONICAL_CONTRACTS.md:153-154``; reconciliation acceptance: "retries sharing
        logical Stage idempotency collapse to one observation group"). Observed at base:
        the keyword input is not accepted (``TypeError``). Expected: identical keys even
        though ``producer_attempt_id`` differs.
        """
        raw = dict(GROUP_BASE)
        first = self._call(dict(raw, producer_attempt_id="attempt-1"),
                           stage_idempotency_key="IDEM-stage-1")
        retry = self._call(dict(raw, producer_attempt_id="attempt-2"),
                           stage_idempotency_key="IDEM-stage-1")
        self.assertEqual(first["disposition"], "ADMITTED", first)
        self.assertEqual(retry["disposition"], "ADMITTED", retry)
        self.assertEqual(
            first["record"]["observation_group_key"],
            retry["record"]["observation_group_key"],
            "a retry sharing the logical Stage idempotency key must collapse to one group",
        )

    def test_r6_non_mapping_raw_input_rejects_deterministically_without_exception(self):
        """RED: a non-mapping candidate must produce a deterministic disposition.

        Observed at base: ``None``/``5``/``3.5`` raise ``TypeError: argument of type
        'X' is not a container or iterable``; ``'str'``/``[1]``/``()``/``set()``/``b'x'``
        raise ``AttributeError: 'X' object has no attribute 'get'``. Expected:
        ``REJECTED`` with reason codes, identically on repeat, never an exception.
        """
        non_mappings = (None, "str", 5, 3.5, [1], [], (), set(), b"x", True)
        for raw in non_mappings:
            with self.subTest(raw=repr(raw)):
                first = self._call(raw)
                second = self._call(copy.deepcopy(raw))
                self.assertEqual(first["disposition"], "REJECTED", first)
                self.assertTrue(first["reason_codes"], "a rejection needs a reason code")
                self.assertEqual(first, second, "the disposition must be deterministic")

    def test_r7_malformed_top_level_invocation_provenance_rejects_without_exception(self):
        """RED: a malformed top-level ``invocation_provenance`` bypasses validation.

        ``invocation_provenance`` is in ``A1_OPTIONAL_FIELDS`` (ingress.py:22), so a
        caller-supplied value is copied into the record verbatim (ingress.py:88)
        without passing ``_valid_provenance``. Observed at base:
        ``validate_candidate(dict(BASE_A1, invocation_provenance={}))`` -> ``ADMITTED``
        with ``record["invocation_provenance"] == {}``, which fails Appendix A.1
        (lines 7824-7831) with 4 "missing required" schema errors. This is M-8 mutation
        #3 ("``invocation_provenance={}`` (empty object)") in its only currently
        reachable spelling. Expected: ``REJECTED`` with reason codes, never an exception.
        """
        malformed = (
            {},
            [],
            {"method_kind": "deterministic"},
            {"method_kind": "bogus", "tool": "t", "derivation": "d", "config_digest": "c"},
        )
        for provenance in malformed:
            with self.subTest(invocation_provenance=repr(provenance)):
                out = self._call(dict(BASE_A1, invocation_provenance=provenance))
                self.assertEqual(out["disposition"], "REJECTED", out)
                self.assertTrue(out["reason_codes"], "a rejection needs a reason code")

    def test_r8_canonical_logical_identity_is_the_run_manifest_idempotency_key(self):
        """RED: the grouping identity must be the run manifest's logical idempotency key.

        The canonical Stage-attempt record separates the attempt ID from the logical
        idempotency key (``CANONICAL_CONTRACTS.md:153-154``), and Gate-3's
        ``schemas/gate3/run_manifest.json`` requires both. ``producer_attempt_id`` is the
        attempt ID and must NOT be what distinguishes groups. Observed at base: the
        identity cannot be supplied at all (``TypeError`` on the keyword call).
        """
        schema = json.loads(RUN_MANIFEST_SCHEMA.read_text())
        self.assertIn("attempt_id", schema["required"])
        self.assertIn("idempotency_key", schema["required"])
        self.assertEqual(schema["properties"]["idempotency_key"], {"type": "string"})
        self.assertEqual(schema["properties"]["attempt_id"], {"type": "string"})

        raw = dict(GROUP_BASE)
        same_identity = self._call(dict(raw, producer_attempt_id="attempt-1"),
                                   stage_idempotency_key="IDEM-stage-1")
        different_identity = self._call(dict(raw, producer_attempt_id="attempt-1"),
                                        stage_idempotency_key="IDEM-stage-2")
        self.assertEqual(same_identity["disposition"], "ADMITTED", same_identity)
        self.assertEqual(different_identity["disposition"], "ADMITTED", different_identity)
        self.assertNotEqual(
            same_identity["record"]["observation_group_key"],
            different_identity["record"]["observation_group_key"],
            "attempt.idempotency_key, not producer_attempt_id, distinguishes observation groups",
        )

    # ------------------------------------------------------------------ GUARD
    def test_g1_honest_a1_candidate_is_admitted(self):
        """GUARD (positive control): an honest A.1-shaped candidate is still ADMITTED."""
        out = self._call(dict(BASE_A1))
        self.assertEqual(out["disposition"], "ADMITTED", out)
        self.assertEqual(out["reason_codes"], [])
        self.assertEqual(out["downgrades"], [])
        self.assertIs(out["record"]["binding_eligible"], False)
        self.assertIsInstance(out["record"]["observation_group_key"], str)

    def test_g2_original_m8_mutations_reject_deterministically(self):
        """GUARD: the original six M-8 mutations + bool endpoints are already closed.

        Observed at base: each -> ``REJECTED`` with the expected reason code and no
        exception. This is the exception-free half of FR-05's acceptance clause, and it
        must stay green.
        """
        for mutation, expected in M8_MUTATIONS:
            with self.subTest(mutation=mutation):
                out = self._call(dict(BASE_A1, **mutation))
                self.assertEqual(out["disposition"], "REJECTED", out)
                self.assertIn(expected, out["reason_codes"])

    def test_g3_bool_endpoints_reject_deterministically(self):
        """GUARD: Python ``bool`` is an ``int`` subclass and must still be rejected."""
        for mutation in ({"start": True}, {"end": True}, {"start": True, "end": False}):
            with self.subTest(mutation=mutation):
                out = self._call(dict(BASE_A1, **mutation))
                self.assertEqual(out["disposition"], "REJECTED", out)
                self.assertIn("INTERVAL_ENDPOINTS_NOT_INTEGERS", out["reason_codes"])

    def test_g4_cold_list_and_dict_enum_shapes_reject_deterministically(self):
        """GUARD: Cold list/dict enum-shaped values are already deterministic on A.

        Contract §5 line 154 requires the M-8 battery be "extend[ed] with Cold list/dict
        enum cases"; measured on A these already ``REJECTED`` (candidate B's set-based
        validator is what raised, and it is REJECT: reconciliation :382). Locked here so
        GREEN cannot regress them.
        """
        fields = ("time_domain", "evidence_class", "producer_kind", "assertion_status",
                  "refinement_eligibility", "provider_status")
        for field in fields:
            for shape in (["source_pts"], {"x": 1}):
                with self.subTest(field=field, shape=shape):
                    out = self._call(dict(BASE_A1, **{field: shape}))
                    self.assertEqual(out["disposition"], "REJECTED", out)
                    self.assertTrue(out["reason_codes"])

    def test_g5_precision_container_is_deterministically_non_admitted(self):
        """GUARD: a container ``precision`` is deterministically non-ADMITTED today.

        Observed at base: ``DOWNGRADED`` with ``UNRECOGNISED_PRECISION``. This is not
        ADMITTED, carries a code, and never raises, so FR-05's acceptance line holds for
        it; it is recorded as a guard (not a RED) and is NOT asserted to be REJECTED.
        """
        for shape in (["source_pts"], {"x": 1}):
            with self.subTest(shape=shape):
                out = self._call(dict(BASE_A1, precision=shape))
                self.assertNotEqual(out["disposition"], "ADMITTED", out)
                self.assertTrue(list(out["reason_codes"]) + list(out["downgrades"]))

    def test_g6_producer_attempt_id_alone_does_not_distinguish_group_keys(self):
        """GUARD: ``producer_attempt_id`` must NOT be what distinguishes groups.

        Observed at base: two records differing only in ``producer_attempt_id`` share one
        key. This must remain true after GREEN: the attempt ID is not the logical
        Stage-attempt idempotency identity (``CANONICAL_CONTRACTS.md:153-154``).
        """
        raw = dict(GROUP_BASE)
        first = self._group_key(dict(raw, producer_attempt_id="attempt-1"))
        second = self._group_key(dict(raw, producer_attempt_id="attempt-2"))
        self.assertEqual(
            first, second,
            "a differing producer_attempt_id alone must not split an observation group",
        )

    def test_g7_replay_of_an_identical_record_is_group_key_stable(self):
        """GUARD: re-validating the same record is idempotent on the group key."""
        raw = dict(GROUP_BASE, producer_attempt_id="attempt-1")
        first = self._group_key(copy.deepcopy(raw))
        second = self._group_key(copy.deepcopy(raw))
        self.assertEqual(first, second)
        self.assertIsInstance(first, str)

    def test_g8_source_domain_without_deterministic_provenance_downgrades(self):
        """GUARD: the canonical A downgrade path still behaves as design §6 requires.

        A source domain without recorded deterministic provenance is semantically
        downgraded (``semantic_seconds`` / ``semantic-window`` / ``UNCERTAIN`` /
        ``NOT_ELIGIBLE``) and the original claim is preserved first-class.
        """
        raw = dict(
            GROUP_BASE,
            time_domain="source_pts",
            precision="source-pts",
            time_base_or_rate={"num": 1, "den": 30000},
            assertion_status="ACTIVE",
            refinement_eligibility="ELIGIBLE",
        )
        out = self._call(raw)
        self.assertEqual(out["disposition"], "DOWNGRADED", out)
        self.assertIn("EXACTNESS_WITHOUT_RECORDED_DETERMINISTIC_PROVENANCE", out["downgrades"])
        record = out["record"]
        self.assertEqual(record["time_domain"], "semantic_seconds")
        self.assertEqual(record["precision"], "semantic-window")
        self.assertEqual(record["assertion_status"], "UNCERTAIN")
        self.assertEqual(record["refinement_eligibility"], "NOT_ELIGIBLE")
        self.assertIs(record["binding_eligible"], False)
        self.assertIsInstance(record["original_claim"], dict)
        self.assertEqual(record["original_claim"]["time_domain"], "source_pts")
        self.assertEqual(record["original_claim"]["evidence_class"], raw["evidence_class"])
        self.assertEqual(record["original_claim"]["producer_attempt_id"], raw["producer_attempt_id"])

    def test_g9_invocation_ref_absent_blank_or_null_rejects_deterministically(self):
        """GUARD: an absent/blank/null ``invocation_ref`` already rejects deterministically."""
        for raw in (
            {k: v for k, v in BASE_A1.items() if k != "invocation_ref"},
            dict(BASE_A1, invocation_ref=""),
            dict(BASE_A1, invocation_ref=None),
        ):
            with self.subTest(raw=raw):
                out = self._call(raw)
                self.assertEqual(out["disposition"], "REJECTED", out)
                self.assertTrue(out["reason_codes"])


if __name__ == "__main__":
    unittest.main()

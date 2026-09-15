"""FR-07 D1(c) permanent regression — attestation-attempt identity must be bindable end-to-end.

Authority (base SHA ``ec59280d9699c33c11e449a9d272fa2732f391a3``):

* ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94`` (FR-07): required result
  "receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives
  completeness/success from attributable evidence."
* ``schemas/gate3/verifier_attestation.json:12``: ``verifier_attempt_id`` is a required,
  ``minLength: 1`` identity field of the frozen verifier representation (A.10).
* ``schemas/gate3/run_manifest.json`` / ``src/gate3/runmanifest.py:146-159`` (FR-08): the run
  manifest carries the canonical *run* identity ``run_id`` plus the unique per-attempt
  ``attempt_id`` (``generate_attempt_id``), and ``tests/gate3/test_fr09_resource_recovery.py``
  binds the same attempt identity into the lease.
* The D1(c) gap recorded at ``src/gate3/receipt.py:51-58`` and
  ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md:1123-1129``:
  ``verify.py`` minted an independent ``vatt_<hash>`` value, so on every honest chain
  ``attestation.verifier_attempt_id != expected_verifier_attempt_id``.

Observed pre-fix (this module, base SHA): the producer exposed no channel for the canonical run
attempt identity at all, so the two identities could never agree; the honest-chain probe printed
``attestation_verifier_attempt_id = "vatt_<hash>"`` against
``caller_expected_verifier_attempt_id = "a"`` and ``run_manifest_attempt_id = "attempt-..."``
(see the lane memo §4).

The receipt-side equality check itself lives in ``src/gate3/receipt.py`` (another lane's owned
path); it is delivered as an exact ``ROOT_RESERVED_EDIT_REQUEST`` in the lane memo §6/§10.  These
tests pin the producer/persisted-attestation half in the lane's own writable path.
"""
from __future__ import annotations

import inspect
import json
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.runmanifest import build_run_manifest
from gate3.verify import build_verifier_attestation_from_re_derivation, run_verification

TOOL = {"name": "g3-d1c", "version": "0.1"}
RUN_ATTEMPT = "run-attempt-0001"
OTHER_ATTEMPT = "run-attempt-0002"


def _chain(d):
    o = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
    m = parse_iso_bmff_timing(o["path"])
    t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    r = refine(
        t,
        (0, 50),
        attempt_id="d1c-att",
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="d1c-rev",
        source_content_digest=o["sha256"],
        stream_index=0,
        container_path=o["path"],
    )
    return o, r


def _run_manifest(**overrides):
    kwargs = dict(
        run_id="d1c-run",
        attempt_id=RUN_ATTEMPT,
        idempotency_key="d1c-idem",
        input_revision_refs=["d1c-candidate"],
        policy_decision_refs=[],
        profile_config_digests=[],
        tool_runtime_observations={},
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref=None,
    )
    kwargs.update(overrides)
    return build_run_manifest(**kwargs)


class TestFxD1cAttestationAttemptBinding(unittest.TestCase):
    """The canonical attempt identity must be a caller/run-supplied binding, not a private label."""

    # ------------------------------------------------------------ interface (RED pre-fix)
    def test_producer_accepts_a_caller_supplied_run_attempt_identity(self):
        """FR-07 D1(c): the producer must expose the run/attempt identity channel at all.

        Pre-fix this fails because ``build_verifier_attestation_from_re_derivation`` has no such
        parameter, so no caller can ever make the attestation attempt equal the run attempt.
        """
        params = inspect.signature(build_verifier_attestation_from_re_derivation).parameters
        self.assertIn(
            "attempt_id",
            params,
            "the verifier-attestation producer must accept the canonical run attempt identity "
            "(run manifest / lease attempt) so FR-07 D1(c) is bindable end-to-end",
        )
        with scratch_dir("d1c-interface") as d:
            o, r = _chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"], attempt_id=RUN_ATTEMPT
            )
            self.assertEqual(att["verifier_attempt_id"], RUN_ATTEMPT)

    # ------------------------------------------------------------------- producer binding
    def test_producer_records_the_supplied_run_attempt_verbatim(self):
        with scratch_dir("d1c-producer") as d:
            o, r = _chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"], attempt_id=RUN_ATTEMPT
            )
            self.assertEqual(
                att["verifier_attempt_id"],
                RUN_ATTEMPT,
                "the persisted attestation must record the exact run attempt it verifies for",
            )
            self.assertEqual(att["agreement"], "AGREE")

    def test_run_verification_records_the_supplied_run_attempt_in_the_persisted_report(self):
        with scratch_dir("d1c-persisted") as d:
            o, r = _chain(d)
            run_verification(
                evidence_dir=str(d),
                subjects=[r],
                container_path=o["path"],
                attempt_id=RUN_ATTEMPT,
            )
            persisted = json.loads((pathlib.Path(d) / "verification-report.json").read_text())
            self.assertEqual(
                persisted["attestation"]["verifier_attempt_id"],
                RUN_ATTEMPT,
                "the run attempt identity must survive persistence, or the receipt consumer has "
                "nothing exact to bind against",
            )

    def test_honest_chain_attempt_identity_agrees_with_the_run_manifest(self):
        """Producer + persisted attestation + run manifest agree on one canonical identity."""
        with scratch_dir("d1c-manifest") as d:
            o, r = _chain(d)
            manifest = _run_manifest()
            rep = run_verification(
                evidence_dir=str(d),
                subjects=[r],
                container_path=o["path"],
                attempt_id=manifest["attempt_id"],
            )
            att = rep["attestation"]
            self.assertEqual(att["verifier_attempt_id"], manifest["attempt_id"])
            self.assertEqual(
                att["verifier_attempt_id"],
                "run-attempt-0001",
                "the intended edit supplies the run/attempt id from the persisted run manifest "
                "(and the lease attempt) as the single canonical identity",
            )

    # ------------------------------------------------------------------- attacker cases
    def test_wrong_run_attempt_is_recorded_verbatim_and_stays_distinguishable(self):
        """Attacker: a different run's attempt must not be substituted with the true one.

        The receipt consumer's clause is exact equality against the canonical run attempt, so a
        wrong identity must remain observable and unequal (the consumer hunk is delivered as a
        ``ROOT_RESERVED_EDIT_REQUEST``).
        """
        with scratch_dir("d1c-wrong") as d:
            o, r = _chain(d)
            manifest = _run_manifest()
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"], attempt_id=OTHER_ATTEMPT
            )
            self.assertEqual(att["verifier_attempt_id"], OTHER_ATTEMPT)
            self.assertNotEqual(
                att["verifier_attempt_id"],
                manifest["attempt_id"],
                "a mismatched run attempt must remain unequal to the run manifest's attempt, so "
                "the consumer's equality clause blocks it",
            )

    def test_two_distinct_run_attempts_produce_two_distinct_bound_identities(self):
        with scratch_dir("d1c-distinct") as d:
            o, r = _chain(d)
            first = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"], attempt_id=RUN_ATTEMPT
            )["verifier_attempt_id"]
            second = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"], attempt_id=OTHER_ATTEMPT
            )["verifier_attempt_id"]
            self.assertEqual((first, second), (RUN_ATTEMPT, OTHER_ATTEMPT))
            self.assertNotEqual(first, second)

    def test_absent_or_blank_attempt_identity_never_yields_a_falsy_identity(self):
        """A.10 requires ``minLength: 1``; an unbound producer may mint, never emit ``""``/None."""
        with scratch_dir("d1c-blank") as d:
            o, r = _chain(d)
            for supplied in (None, "", "   "):
                with self.subTest(attempt_id=supplied):
                    att = build_verifier_attestation_from_re_derivation(
                        subjects=[r], container_path=o["path"], attempt_id=supplied
                    )
                    value = att["verifier_attempt_id"]
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())
                    self.assertNotEqual(value, RUN_ATTEMPT)

    # ---------------------------------------------------------------- positive controls
    def test_default_minting_is_preserved_when_no_run_attempt_is_supplied(self):
        """Design intent: with no caller identity the producer may keep minting its own attempt."""
        with scratch_dir("d1c-mint") as d:
            o, r = _chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o["path"]
            )
            value = att["verifier_attempt_id"]
            self.assertIsInstance(value, str)
            self.assertTrue(value.startswith("vatt_"), value)

    def test_unbound_honest_chain_still_verifies_and_agrees(self):
        """Positive control: supplying the run attempt must not disturb the honest verdict."""
        with scratch_dir("d1c-green") as d:
            o, r = _chain(d)
            rep = run_verification(
                evidence_dir=str(d),
                subjects=[r],
                container_path=o["path"],
                attempt_id=RUN_ATTEMPT,
            )
            self.assertEqual(rep["attestation"]["agreement"], "AGREE")
            self.assertIs(rep["attestation"]["independent_of_producer"], True)
            self.assertTrue(rep["mandatory_checks_passed"])


if __name__ == "__main__":
    unittest.main()

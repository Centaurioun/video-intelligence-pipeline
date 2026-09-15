"""FX-4 permanent regression — technical QC may not PASS over support whose own attestation
observation records an identity failure.

Authority (base SHA ``ec59280d9699c33c11e449a9d272fa2732f391a3``):

* ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:132-136`` (FR-14): required result
  "every deterministic support item consumed for technical PASS is independently admissibly
  verified"; acceptance "one verified plus one unverified support cannot PASS; fully verified
  support can; synthetic editorial authority remains blocked."
* same contract ``:84-88`` (FR-06): acceptance "same-path producer/verifier, missing/contradictory
  identities, wrong subject/digest/stream, missing runtime identity, or contract mismatch fail
  closed."
* ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/memos/
  C-B-adversarial-falsegreen.md:72-84`` (FX-4, reproduced by the root at ledger §17):
  ``observation_source_bytes_match: false`` yet technical ``status: "PASS"`` (probe4 case viii);
  a wrong-stream support also PASSes (probe4 case vii); ``mandatory_checks_passed`` returns
  ``(True, [])`` for the same contradictory attestation (case ii) and for
  ``producing_entry_point_ids == [verifier_entry_point_id]`` (case iii).

Observed pre-fix (this module, base SHA): every ``test_..._refuse_...``/``..._blocks_...`` case
below returned ``"PASS"``/``(True, [])`` because

* ``src/gate3/qc.py:39-43`` delegates each item to ``evidence.may_consume_for_pass``, which
  (``src/gate3/evidence.py:45-53``) only compares the record's ``stream_index`` with the
  *attestation's own* ``measured_stream_index`` and never reads
  ``source_bytes_match``/``stream_identity_matches``/``endpoints_are_pts_members``, and never
  re-measures the named bytes; and
* ``src/gate3/verify.py:75-107`` inspects field presence and the two top-level booleans only.

Every assertion is on a real synthetic container / real verifier attestation.  No archive, no
network, no production path.
"""
from __future__ import annotations

import copy
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import VERIFIER_ID, mandatory_checks_passed, run_verification

TOOL = {"name": "g3-fx04", "version": "0.1"}
CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]


def _honest(d):
    """A real synthetic container, its honest refinement, and the honest verifier report."""
    o = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
    m = parse_iso_bmff_timing(o["path"])
    t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    r = refine(
        t,
        (0, 50),
        attempt_id="fx04-att",
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="fx04-rev",
        source_content_digest=o["sha256"],
        stream_index=0,
        container_path=o["path"],
    )
    rep = run_verification(evidence_dir=str(d), subjects=[r], container_path=o["path"])
    return o, m, r, rep


def _honest_multi(d):
    """Honest verifier report over two real subjects of one container (AGREE, both verified)."""
    o = generate_fixture("cfr_4s_shape", d, out_name="b.mp4")
    m = parse_iso_bmff_timing(o["path"])
    t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    subjects = [
        refine(
            t,
            interval,
            attempt_id=f"fx04-p{i}",
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id="fx04-rev",
            source_content_digest=o["sha256"],
            stream_index=0,
            container_path=o["path"],
        )
        for i, interval in enumerate(((0, 50), (25, 50)))
    ]
    rep = run_verification(evidence_dir=str(d), subjects=subjects, container_path=o["path"])
    return o, subjects, rep


def _qc(o, r, att, *, records=None, refs=None, **overrides):
    kwargs = dict(
        report_id="fx04-q",
        artifact_id="fx04-art",
        qc_scope="technical",
        checks=CHECK_PASS,
        supporting_evidence_refs=list(refs if refs is not None else [r["refinement_id"]]),
        verifier_attestation=att,
        support_records=dict(records if records is not None else {r["refinement_id"]: r}),
        source_content_digest=o["sha256"],
    )
    kwargs.update(overrides)
    return QCReport(**kwargs)


def _tamper(rep, **observation_fields):
    """Deep-copy the honest report and rewrite every observation's recorded outcome fields.

    Returning a *copy* keeps the honest fixture intact so each test is an independent variable.
    """
    bad = copy.deepcopy(rep)
    for ob in bad["attestation"]["observations"]:
        ob.update(observation_fields)
    return bad


class TestFx04TechnicalQcIdentitySeam(unittest.TestCase):
    """A technical PASS is impossible when consumed evidence records an identity failure."""

    # ------------------------------------------------------- consumed-observation failures
    def test_qc_refuses_source_bytes_disagreement_recorded_by_its_own_observation(self):
        """probe4 case viii: the consumed observation records ``source_bytes_match: false``."""
        with scratch_dir("fx04-viii") as d:
            o, _, r, rep = _honest(d)
            bad = _tamper(rep, source_bytes_match=False)
            self.assertIs(
                bad["attestation"]["observations"][0]["source_bytes_match"],
                False,
                "setup failed: the tampered attestation must record its own failure",
            )
            self.assertNotEqual(
                _qc(o, r, bad["attestation"]).status,
                "PASS",
                "a technical PASS consumed support whose own attestation observation records "
                "source-byte disagreement (FX-4 / FR-14)",
            )

    def test_qc_refuses_stream_identity_disagreement_recorded_by_its_own_observation(self):
        with scratch_dir("fx04-stream") as d:
            o, _, r, rep = _honest(d)
            bad = _tamper(rep, stream_identity_matches=False)
            self.assertEqual(_qc(o, r, bad["attestation"]).status, "BLOCKED")

    def test_qc_refuses_endpoint_disagreement_recorded_by_its_own_observation(self):
        with scratch_dir("fx04-endpoints") as d:
            o, _, r, rep = _honest(d)
            bad = _tamper(rep, endpoints_are_pts_members=False)
            self.assertEqual(_qc(o, r, bad["attestation"]).status, "BLOCKED")

    def test_qc_refuses_tail_disagreement_recorded_by_its_own_observation(self):
        with scratch_dir("fx04-tail") as d:
            o, _, r, rep = _honest(d)
            bad = _tamper(rep, tail_matches_measured_tail=False)
            self.assertEqual(_qc(o, r, bad["attestation"]).status, "BLOCKED")

    def test_qc_refuses_observation_digest_that_disagrees_with_its_own_summary_boolean(self):
        """A summary boolean alone is not evidence: the typed digests must agree with it."""
        with scratch_dir("fx04-declared-digest") as d:
            o, _, r, rep = _honest(d)
            bad = _tamper(rep, measured_source_digest="f" * 64)
            ob = bad["attestation"]["observations"][0]
            self.assertIs(ob["source_bytes_match"], True)
            self.assertNotEqual(ob["declared_source_digest"], ob["measured_source_digest"])
            self.assertEqual(_qc(o, r, bad["attestation"]).status, "BLOCKED")

    def test_qc_refuses_unverified_observation_for_an_unconsumed_certified_subject(self):
        """Complete coverage: an AGREE attestation may not carry any observation that records a
        failure, even for a subject this report does not list as a support ref."""
        with scratch_dir("fx04-unconsumed") as d:
            o, subjects, rep = _honest_multi(d)
            consumed, unconsumed = subjects
            bad = copy.deepcopy(rep)
            bad["attestation"]["observations"][1]["source_bytes_match"] = False
            self.assertEqual(
                bad["attestation"]["observations"][1]["refinement_id"],
                unconsumed["refinement_id"],
            )
            self.assertEqual(
                _qc(
                    o,
                    consumed,
                    bad["attestation"],
                    records={consumed["refinement_id"]: consumed},
                ).status,
                "BLOCKED",
            )

    # ------------------------------------------------------------- named-byte re-measurement
    def test_qc_refuses_wrong_stream_support_not_present_in_the_named_bytes(self):
        """probe4 case vii: real bytes are stream 0; attestation AND record both declare 1."""
        with scratch_dir("fx04-vii") as d:
            o, m, r, rep = _honest(d)
            att = copy.deepcopy(rep["attestation"])
            for ob in att["observations"]:
                ob["measured_stream_index"] = 1
                ob["claimed_stream_index"] = 1
            record = dict(r, stream_index=1)
            self.assertEqual(
                m["stream_index"],
                0,
                "setup failed: the named bytes must be selected stream 0",
            )
            self.assertEqual(
                _qc(o, r, att, records={r["refinement_id"]: record}).status,
                "BLOCKED",
                "a wrong-stream support was accepted although the named bytes select stream 0 "
                "(FX-4 wrong-stream case)",
            )

    def test_qc_refuses_attestation_whose_named_bytes_cannot_be_re_measured(self):
        with scratch_dir("fx04-named-bytes") as d:
            o, _, r, rep = _honest(d)
            att = copy.deepcopy(rep["attestation"])
            att["named_inputs"] = ["/nonexistent/fx04-named-bytes.mp4"]
            self.assertEqual(_qc(o, r, att).status, "BLOCKED")

    def test_qc_refuses_support_record_whose_stream_disagrees_with_the_named_bytes(self):
        with scratch_dir("fx04-record-stream") as d:
            o, _, r, rep = _honest(d)
            record = dict(r, stream_index=3)
            self.assertEqual(
                _qc(o, r, rep["attestation"], records={r["refinement_id"]: record}).status,
                "BLOCKED",
            )

    # ------------------------------------------------- verify.mandatory_checks_passed (probe4 ii/iii)
    def test_mandatory_checks_refuse_observation_recording_source_bytes_failure(self):
        """probe4 case ii: observations record failure while ``agreement`` stays AGREE."""
        with scratch_dir("fx04-mc-ii") as d:
            _, _, _, rep = _honest(d)
            bad = _tamper(rep, source_bytes_match=False)
            self.assertEqual(bad["attestation"]["agreement"], "AGREE")
            ok, failures = mandatory_checks_passed(bad)
            self.assertFalse(
                ok,
                "mandatory_checks_passed accepted an attestation whose own observations record "
                "source-byte disagreement (FX-4 case ii)",
            )
            self.assertTrue(failures)

    def test_mandatory_checks_refuse_producing_entry_point_equal_to_the_verifier(self):
        """probe4 case iii: producing and verifying entry points are not disjoint."""
        with scratch_dir("fx04-mc-iii") as d:
            _, _, _, rep = _honest(d)
            bad = copy.deepcopy(rep)
            bad["attestation"]["producing_entry_point_ids"] = [VERIFIER_ID]
            self.assertEqual(bad["attestation"]["verifier_entry_point_id"], VERIFIER_ID)
            self.assertFalse(
                mandatory_checks_passed(bad)[0],
                "mandatory_checks_passed accepted an attestation that names the verifier itself "
                "as a producing entry point (FR-06 independence)",
            )

    # --------------------------------------------------------------------- positive controls
    def test_honest_fully_verified_support_still_passes(self):
        with scratch_dir("fx04-green-1") as d:
            o, _, r, rep = _honest(d)
            self.assertEqual(rep["attestation"]["agreement"], "AGREE")
            self.assertEqual(_qc(o, r, rep["attestation"]).status, "PASS")

    def test_honest_multi_subject_support_still_passes(self):
        with scratch_dir("fx04-green-2") as d:
            o, subjects, rep = _honest_multi(d)
            att = rep["attestation"]
            refs = list(att["subject_assertion_refs"])
            records = {s["refinement_id"]: s for s in subjects}
            self.assertEqual(set(refs), set(records))
            self.assertEqual(
                _qc(o, subjects[0], att, records=records, refs=refs).status, "PASS"
            )

    def test_honest_mandatory_checks_still_pass(self):
        with scratch_dir("fx04-green-3") as d:
            _, _, _, rep = _honest(d)
            self.assertTrue(mandatory_checks_passed(rep)[0])


if __name__ == "__main__":
    unittest.main()

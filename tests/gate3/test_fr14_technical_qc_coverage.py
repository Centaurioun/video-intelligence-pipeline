"""FR-14 RED — complete technical-QC verifier coverage (tests only).

Authority (base SHA 1ef3d1c81d42cb9a1600b5b77bac6c758be12331):

* ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:132-136`` (FR-14):
  required result "every deterministic support item consumed for technical PASS is
  independently admissibly verified"; acceptance "one verified plus one unverified support
  cannot PASS; fully verified support can; synthetic editorial authority remains blocked."
* same contract ``:38-40`` (frozen rules): "technical and editorial QC remain distinct";
  "synthetic human structural testing does not create real editorial authority".
* ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md``
  R-02.b — the binding additive QC interface this RED is written against:
  ``support_records: dict[str, dict]`` + ``source_content_digest: str | None``; for
  ``qc_scope == "technical"`` the status is ``BLOCKED`` unless *every* ref in
  ``supporting_evidence_refs`` has a record for which
  ``gate3.evidence.may_consume_for_pass(record, attestation, source_content_digest=<digest>)``
  is ``True``; an explicit digest that disagrees with ``named_input_digest`` is itself blocking;
  all existing whole-report conditions are retained; the set-intersection test is replaced.

Observed at base (L09 probe; re-measured here): ``src/gate3/qc.py:19`` tests only a **set
intersection** between ``verifier_attestation["subject_assertion_refs"]`` and
``supporting_evidence_refs``, so ONE covered subject carries unlimited unverified support.
``gate3.evidence.may_consume_for_pass`` (``evidence.py:19``) and ``attestation_covers``
(``evidence.py:16``) already implement the correct per-item predicate with **zero callers**.

This module is tests only: no production file is modified, and
``schemas/gate3/qc_report.json`` is not touched (FR-10-owned, R-03.2).
"""
import dataclasses
import unittest

from gate3.attestation import build_fixture_attestation
from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.evidence import may_consume_for_pass
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification

TOOL = {"name": "g3-fr14-red", "version": "0.1"}
CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
UNVERIFIED_REF = "support_unverified_0001"

# R-02.b is an ADDITIVE interface: at the base SHA QCReport does not yet declare the two new
# fields. This constructor forwards them only when the dataclass declares them, so the
# assertions below are byte-identical before and after GREEN. At base the records are dropped
# and every RED assertion fails for the functional reason (unverified support still reaches
# PASS) — the defect, not an import/typo/helper error. If GREEN adds the fields they are
# genuinely supplied and exercised; if GREEN ignores them the RED stays red.
_QC_FIELDS = {f.name for f in dataclasses.fields(QCReport)}


def _qc(**kwargs):
    return QCReport(**{k: v for k, v in kwargs.items() if k in _QC_FIELDS})


def _container(d, out_name="a.mp4"):
    """Real synthetic container + parsed PTS table (fixturegen, no archive/media)."""
    o = generate_fixture("cfr_4s_shape", d, out_name=out_name)
    m = parse_iso_bmff_timing(o["path"])
    t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    return o, m, t


def _refine(t, o, interval, attempt):
    return refine(
        t,
        interval,
        attempt_id=attempt,
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="rev",
        source_content_digest=o["sha256"],
        stream_index=0,
        container_path=o["path"],
    )


def _attestation(d, o, subjects):
    """Genuine verifier attestation over real named bytes (AGREE path)."""
    return run_verification(evidence_dir=d, subjects=list(subjects), container_path=o["path"])["attestation"]


class TestFR14TechnicalQCCoverage(unittest.TestCase):
    # ------------------------------------------------------------------ helpers
    def _honest(self, d, intervals, attempts):
        o, m, t = _container(d)
        subjects = [_refine(t, o, iv, at) for iv, at in zip(intervals, attempts)]
        att = _attestation(d, o, subjects)
        self.assertEqual(att["agreement"], "AGREE", "fixture must yield a genuine AGREE attestation")
        self.assertTrue(att["independent_of_producer"])
        return o, subjects, att

    def _covered_record(self, r, **overrides):
        rec = dict(r)
        rec.update(overrides)
        return rec

    # ------------------------------------------- R-02.b interface (RED, interface absent)
    def test_r02b_additive_interface_is_declared(self):
        """R-02.b items 1-2: the two additive fields must exist and stay backwards-compatible."""
        names = {f.name for f in dataclasses.fields(QCReport)}
        self.assertIn("support_records", names)
        self.assertIn("source_content_digest", names)
        rep = QCReport(report_id="q", artifact_id="a", qc_scope="technical")
        self.assertEqual(rep.support_records, {})
        self.assertIsNone(rep.source_content_digest)

    # ------------------------------------------------- FR-14 acceptance: cannot PASS
    def test_one_verified_plus_one_unverified_support_cannot_pass(self):
        """FR-14 acceptance: one verified plus one unverified support cannot PASS."""
        with scratch_dir("r14-red-1") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-1"])
            self.assertTrue(
                may_consume_for_pass(r, att, source_content_digest=o["sha256"]),
                "the verified support must be admissible under the frozen predicate",
            )
            unverified = self._covered_record(r, refinement_id=UNVERIFIED_REF)
            self.assertFalse(
                may_consume_for_pass(unverified, att, source_content_digest=o["sha256"]),
                "the unverified support must be refused by the frozen predicate",
            )
            rep = _qc(
                report_id="q1",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[r["refinement_id"], UNVERIFIED_REF],
                verifier_attestation=att,
                support_records={r["refinement_id"]: r, UNVERIFIED_REF: unverified},
                source_content_digest=o["sha256"],
            )
            self.assertNotEqual(rep.status, "PASS")
            self.assertEqual(rep.status, "BLOCKED")
            self.assertNotEqual(rep.to_record()["edit_qc_status"], "PASS")

    def test_support_coverage_is_per_item_not_majority(self):
        """FR-14 acceptance enforced per item: verified volume cannot dilute 5 or 50 unverified."""
        with scratch_dir("r14-red-2") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-2"])
            verified = r["refinement_id"]
            for n in (5, 50):
                with self.subTest(n_unverified=n):
                    refs = [verified] + [f"support_unverified_{i:04d}" for i in range(n)]
                    records = {verified: r}
                    for ref in refs[1:]:
                        records[ref] = self._covered_record(r, refinement_id=ref)
                    rep = _qc(
                        report_id="q-vol",
                        artifact_id="a1",
                        qc_scope="technical",
                        checks=CHECK_PASS,
                        supporting_evidence_refs=refs,
                        verifier_attestation=att,
                        support_records=records,
                        source_content_digest=o["sha256"],
                    )
                    self.assertNotEqual(rep.status, "PASS")
                    self.assertEqual(rep.status, "BLOCKED")

    def test_support_covered_by_one_subject_but_without_record_blocks(self):
        """A ref with no support_records entry is unverified and must block (old interface)."""
        with scratch_dir("r14-red-2b") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-2b"])
            rep = _qc(
                report_id="q-missing",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[r["refinement_id"], UNVERIFIED_REF],
                verifier_attestation=att,
                source_content_digest=o["sha256"],
            )
            self.assertNotEqual(rep.status, "PASS")
            self.assertEqual(rep.status, "BLOCKED")

    def test_missing_support_record_blocks(self):
        """R-02.b item 3: a supporting ref with no support_records entry must block."""
        with scratch_dir("r14-red-3") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-3"])
            verified = r["refinement_id"]
            rep = _qc(
                report_id="q3",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[verified, "support_missing_0001"],
                verifier_attestation=att,
                support_records={verified: r},
                source_content_digest=o["sha256"],
            )
            self.assertNotEqual(rep.status, "PASS")
            self.assertEqual(rep.status, "BLOCKED")

    def test_per_item_admissibility_blocks_even_when_attestation_covers_subject(self):
        """FR-14: each consumed record must itself be admissibly consumable."""
        with scratch_dir("r14-red-4") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-4"])
            verified = r["refinement_id"]
            inadmissible = {
                "not-measured-or-matched": {"evidence_class": "VISUALLY_OBSERVED"},
                "non-deterministic-method": {"method_kind": "model_scored"},
                "not-replayable": {"replay_availability": "not_replayable"},
                "replay-availability-absent": {"replay_availability": None},
            }
            for name, override in inadmissible.items():
                with self.subTest(inadmissible=name):
                    record = self._covered_record(r, **override)
                    self.assertIn(record["refinement_id"], att["subject_assertion_refs"])
                    self.assertFalse(
                        may_consume_for_pass(record, att, source_content_digest=o["sha256"]),
                        f"frozen predicate must refuse the {name} support record",
                    )
                    rep = _qc(
                        report_id="q4",
                        artifact_id="a1",
                        qc_scope="technical",
                        checks=CHECK_PASS,
                        supporting_evidence_refs=[verified],
                        verifier_attestation=att,
                        support_records={verified: record},
                        source_content_digest=o["sha256"],
                    )
                    self.assertNotEqual(rep.status, "PASS")
                    self.assertEqual(rep.status, "BLOCKED")

    def test_explicit_source_content_digest_must_agree_with_attestation(self):
        """R-02.b item 3: an explicit digest disagreeing with named_input_digest blocks."""
        with scratch_dir("r14-red-5") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-5"])
            verified = r["refinement_id"]
            records = {verified: r}
            mismatched = _qc(
                report_id="q5",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[verified],
                verifier_attestation=att,
                support_records=records,
                source_content_digest="0" * 64,
            )
            self.assertNotEqual(mismatched.status, "PASS")
            self.assertEqual(mismatched.status, "BLOCKED")
            self.assertNotEqual("0" * 64, att["named_input_digest"])

    # --------------------------------------------------- positive controls (must stay green)
    def test_fully_verified_support_can_pass(self):
        """FR-14 acceptance: fully verified support CAN PASS (with and without explicit digest)."""
        with scratch_dir("r14-green-1") as d:
            o, (r, r2), att = self._honest(d, [(0, 50), (25, 50)], ["red-p1", "red-p2"])
            refs = list(att["subject_assertion_refs"])
            self.assertEqual(set(refs), {r["refinement_id"], r2["refinement_id"]})
            records = {r["refinement_id"]: r, r2["refinement_id"]: r2}
            for label, digest_kwargs in (
                ("explicit-digest", {"source_content_digest": o["sha256"]}),
                ("attested-digest-default", {}),
            ):
                with self.subTest(digest=label):
                    rep = _qc(
                        report_id="q-ok",
                        artifact_id="a1",
                        qc_scope="technical",
                        checks=CHECK_PASS,
                        supporting_evidence_refs=refs,
                        verifier_attestation=att,
                        support_records=records,
                        **digest_kwargs,
                    )
                    self.assertEqual(rep.status, "PASS")
                    self.assertEqual(rep.to_record()["edit_qc_status"], "PASS")

    def test_matched_deterministic_replayable_support_is_admissible(self):
        """RE-SHAPED under owner ruling R-9 (Spec §10).

        The pre-remediation form relabelled a byte-bound MEASURED record and asserted it was
        admitted. That construction cannot distinguish a byte-bound MATCHED from a fabricated one
        (GEN2-BLK-1). The control is re-shaped to build a GENUINE match: resolvable subject origins
        plus an attributable match/relation artifact. The original relabel-only construction is
        retained below as a NEGATIVE regression.
        """
        with scratch_dir("r14-green-2") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-p3"])
            verified = r["refinement_id"]
            # (a) preserved: the honest subject remains admissible as MEASURED support
            self.assertTrue(may_consume_for_pass(r, att, source_content_digest=o["sha256"]))
            # (b) the relabel-only construction is now REFUSED
            relabelled = self._covered_record(r, evidence_class="MATCHED")
            self.assertFalse(
                may_consume_for_pass(relabelled, att, source_content_digest=o["sha256"]),
                "R-9: relabelling a byte-bound MEASURED record must not confer MATCHED authority",
            )
            # (c) the relabel-only construction cannot reach a technical PASS either (retained
            # whole-report assertion, re-shaped to the R-9 refusal).
            rep = _qc(
                report_id="q-matched",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[verified],
                verifier_attestation=att,
                support_records={verified: relabelled},
                source_content_digest=o["sha256"],
            )
            self.assertEqual(rep.status, "BLOCKED")

    def test_failed_check_still_reports_revise(self):
        """R-02.b item 4: retained whole-report ordering — a non-PASS check is REVISE."""
        with scratch_dir("r14-green-3") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-p4"])
            rep = _qc(
                report_id="q-revise",
                artifact_id="a1",
                qc_scope="technical",
                checks=[{"check": "T1", "result": "FAIL", "evidence_class": "MEASURED"}],
                supporting_evidence_refs=[r["refinement_id"]],
                verifier_attestation=att,
            )
            self.assertEqual(rep.status, "REVISE")

    def test_editorial_scope_report_is_blocked(self):
        """Contract :38 — technical and editorial QC remain distinct; editorial is always BLOCKED."""
        rep = QCReport(
            report_id="q-ed",
            artifact_id="a1",
            qc_scope="editorial",
            checks=[{"check": "E1", "result": "PASS", "evidence_class": "EDITORIAL_INFERENCE"}],
            supporting_evidence_refs=["any"],
        )
        self.assertEqual(rep.status, "BLOCKED")

    def test_fabricated_attestation_cannot_pass(self):
        """Contract :38 — only a verifier-produced attestation may back a technical PASS."""
        with scratch_dir("r14-green-4") as d:
            o, (r,), att = self._honest(d, [(0, 50)], ["red-p5"])
            verified = r["refinement_id"]
            fabricated = {
                "agreement": "AGREE",
                "independent_of_producer": True,
                "subject_assertion_refs": [verified],
                "named_input_digest": att["named_input_digest"],
            }
            rep = _qc(
                report_id="q-fake",
                artifact_id="a1",
                qc_scope="technical",
                checks=CHECK_PASS,
                supporting_evidence_refs=[verified],
                verifier_attestation=fabricated,
                support_records={verified: r},
                source_content_digest=o["sha256"],
            )
            self.assertEqual(rep.status, "BLOCKED")
            self.assertNotIn("verifier_attestation_ref", rep.to_record())

    def test_synthetic_editorial_inference_check_under_technical_raises(self):
        """Contract :38-40 — synthetic structural evidence creates no technical/editorial authority."""
        with self.assertRaises(ValueError):
            QCReport(
                report_id="q-syn",
                artifact_id="a1",
                qc_scope="technical",
                checks=[{"check": "E1", "result": "PASS", "evidence_class": "EDITORIAL_INFERENCE"}],
                supporting_evidence_refs=["any"],
            )

    def test_synthetic_editorial_authority_remains_blocked(self):
        """Contract :38-40 — synthetic human structural testing is not real editorial authority."""
        decision = EditorialDecision(
            decision_id="d1",
            principal_kind="SYNTHETIC_HUMAN",
            principal_ref="fixture",
            decided_on_refinement="ref_x",
            decided_on_revision=1,
            decision_class="ACCEPT",
            rationale="synthetic structural test",
            fixture_scope="SYNTHETIC_FIXTURE",
        )
        self.assertFalse(decision.real_authority_eligible)
        fixture_attestation = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe", "digest", ["oracle"])
        self.assertFalse(fixture_attestation["production_eligible"])
        self.assertFalse(fixture_attestation["real_authority_eligible"])


if __name__ == "__main__":
    unittest.main()

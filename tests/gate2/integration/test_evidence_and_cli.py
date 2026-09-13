"""Evidence is derived from real checks; the CLI and the scans agree with it."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from gate2.evidence import collect_evidence
from gate2.maturity import M2_CRITERIA, M3_CRITERIA
from gate2.verify import EVIDENCE_KEYS, M2_EVIDENCE, M3_EVIDENCE, EvidenceBundle, evaluate_bundle

REPO_ROOT = Path(__file__).resolve().parents[3]
RECEIPTS = REPO_ROOT / "docs/gates/gate2/receipts"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "gate2.cli", *args],
        cwd=REPO_ROOT, capture_output=True, text=True,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )


class TestMapping(unittest.TestCase):
    def test_every_criterion_has_exactly_one_evidence_key(self):
        mapping = {**M2_EVIDENCE, **M3_EVIDENCE}
        self.assertEqual(set(mapping), set(M2_CRITERIA) | set(M3_CRITERIA))
        self.assertEqual(len(set(mapping.values())), len(mapping))

    def test_evidence_keys_are_unique_and_declared(self):
        self.assertEqual(len(EVIDENCE_KEYS), 17)


class TestEmptyFailsClosed(unittest.TestCase):
    def test_empty_bundle_yields_M1(self):
        report = evaluate_bundle(EvidenceBundle(present={}))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertEqual(len(report.failed_criteria), 17)


class TestDerivedEvidence(unittest.TestCase):
    def test_collect_evidence_returns_a_boolean_for_every_key(self):
        present = collect_evidence(REPO_ROOT)
        self.assertEqual(set(present), set(EVIDENCE_KEYS))
        for key, value in present.items():
            self.assertIsInstance(value, bool, msg=key)

    def test_derived_evidence_reaches_M3_on_the_real_repository(self):
        report = evaluate_bundle(EvidenceBundle(present=collect_evidence(REPO_ROOT)))
        self.assertEqual(report.maturity, "M3_SYNTHETIC_READY", msg=str(report.failed_criteria))

    def test_a_tampered_frozen_surface_blocks_M2_itself(self):
        # M2-4 is an M2 criterion, so losing it must fall back to M1, not to M2.
        present = dict(collect_evidence(REPO_ROOT))
        present["frozen_surface_unchanged"] = False
        report = evaluate_bundle(EvidenceBundle(present=present))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-4", report.failed_criteria)

    def test_a_mechanism_dependency_is_detected_by_the_scan(self):
        present = dict(collect_evidence(REPO_ROOT))
        present["no_mechanism_dependency"] = False
        self.assertEqual(evaluate_bundle(EvidenceBundle(present=present)).maturity,
                         "M1_CONTRACTED")


class TestCli(unittest.TestCase):
    def test_maturity_subcommand_derives_M3_from_the_repository(self):
        result = run_cli("maturity")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(json.loads(result.stdout)["maturity"], "M3_SYNTHETIC_READY")

    def test_maturity_subcommand_refuses_M4(self):
        result = run_cli("maturity", "--request-maturity", "M4_OUTCOME_GATED_READY")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("M4", result.stderr + result.stdout)

    def test_run_subcommand_is_deterministic_on_identity(self):
        first = json.loads(run_cli("run", "--seed", "41").stdout)
        second = json.loads(run_cli("run", "--seed", "41").stdout)
        self.assertEqual(first["identity"], second["identity"])

    def test_seal_subcommand_prints_the_freeze_digest(self):
        result = run_cli("seal")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["freeze_digest"]), 64)

    def test_decide_subcommand_returns_BR1(self):
        result = run_cli("decide")
        self.assertEqual(json.loads(result.stdout)["disposition"], "BR-1")

    def test_evidence_subcommand_lists_every_key(self):
        result = run_cli("evidence")
        self.assertEqual(set(json.loads(result.stdout)), set(EVIDENCE_KEYS))


class TestReceipts(unittest.TestCase):
    def test_receipts_exist(self):
        for name in ("m2-scaffolded-receipt.md", "m3-synthetic-ready-receipt.md",
                     "scope-receipt.md"):
            self.assertTrue((RECEIPTS / name).is_file(), msg=name)

    def test_scope_receipt_states_the_required_boundaries(self):
        text = (RECEIPTS / "scope-receipt.md").read_text(encoding="utf-8")
        self.assertIn("not production outcomes", text)
        self.assertIn("No mechanism is adopted", text)
        self.assertIn("M4_OUTCOME_GATED_READY is not claimed", text)
        self.assertIn("not repaired", text)

    def test_m3_receipt_binds_the_approved_design_blob(self):
        text = (RECEIPTS / "m3-synthetic-ready-receipt.md").read_text(encoding="utf-8")
        self.assertIn("APPROVED_DESIGN_BLOB_SHA", text)
        self.assertIn("0fee9ae94c1640e665edd98ac11305838fd099ec", text)
        self.assertIn("certified candidate", text)


class TestEvidencePredicatesAreFalsifiable(unittest.TestCase):
    """Each derived key must be able to go False for a real reason."""

    def test_m2_7_fails_when_a_gate2_artifact_declares_a_network_import(self):
        import tempfile
        from pathlib import Path as _Path
        from gate2.evidence import scan_egress_surface
        self.assertTrue(scan_egress_surface(REPO_ROOT))
        with tempfile.TemporaryDirectory() as tmp:
            planted = _Path(tmp) / "planted.py"
            # Built from parts so this test file does not itself contain the literal
            # that the scanner looks for.
            planted.write_text("import " + "socket" + "\n", encoding="utf-8")
            self.assertFalse(scan_egress_surface(REPO_ROOT, extra_files=(planted,)))

    def test_m2_7_fails_when_a_gate2_artifact_declares_a_media_access(self):
        import tempfile
        from pathlib import Path as _Path
        from gate2.evidence import scan_media_surface
        self.assertTrue(scan_media_surface(REPO_ROOT))
        with tempfile.TemporaryDirectory() as tmp:
            planted = _Path(tmp) / "planted.py"
            planted.write_text("import " + "cv" + "2" + "\n", encoding="utf-8")
            self.assertFalse(scan_media_surface(REPO_ROOT, extra_files=(planted,)))

    def test_m2_7_fails_when_the_scope_attestation_is_missing_or_stale(self):
        import tempfile
        from pathlib import Path as _Path
        from gate2.evidence import egress_attestation_matches_scope
        self.assertTrue(egress_attestation_matches_scope(REPO_ROOT))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(egress_attestation_matches_scope(_Path(tmp)))

    def test_m2_8_fails_when_a_mechanism_has_no_recorded_closure_condition(self):
        from gate2.experiments import MECHANISM_CLOSURE, mechanism_closure_conditions
        self.assertEqual(set(mechanism_closure_conditions()), set(MECHANISM_CLOSURE))
        incomplete = {k: v for k, v in MECHANISM_CLOSURE.items() if k != "lease"}
        self.assertNotIn("lease", mechanism_closure_conditions(incomplete))

    def test_m2_8_fails_when_an_experiment_oracle_is_blank(self):
        from gate2.experiments import EXPERIMENTS, FalsificationExperiment, mechanism_closure_conditions
        blanked = tuple(
            FalsificationExperiment(e.experiment_id, e.owner, e.fixture_kind, "",
                                    e.licensed_on_fail, e.limb_conditional, e.limb_outcomes)
            if e.experiment_id == "T1" else e for e in EXPERIMENTS)
        self.assertNotIn("persistence",
                         mechanism_closure_conditions(experiments=blanked))

    def test_m2_9_is_false_when_the_protocol_declares_no_experiment_local_bound(self):
        from gate2.decision import Disposition
        from gate2.metaguard import check_clean_negative_reachable
        result = check_clean_negative_reachable(
            declared_dispositions=[m.value for m in Disposition],
            bounds={}, observations_are_complete=False)
        self.assertFalse(result.reachable)

    def test_m2_9_requires_the_independent_certifier_confirmation(self):
        confirmation = (REPO_ROOT
                        / "docs/gates/gate2/receipts/metaguard-certifier-confirmation.md")
        self.assertTrue(confirmation.is_file())
        text = confirmation.read_text(encoding="utf-8")
        for phrase in ("BR-1", "NO_DEFICIT_OBSERVED", "independent"):
            self.assertIn(phrase, text)

    def test_losing_m2_9_evidence_blocks_M2(self):
        present = dict(collect_evidence(REPO_ROOT))
        present["metaguard_reachable"] = False
        report = evaluate_bundle(EvidenceBundle(present=present))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-9", report.failed_criteria)

    def test_losing_m2_7_evidence_blocks_M2(self):
        present = dict(collect_evidence(REPO_ROOT))
        present["local_only_zero_egress"] = False
        report = evaluate_bundle(EvidenceBundle(present=present))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-7", report.failed_criteria)

    def test_losing_m2_8_evidence_blocks_M2(self):
        present = dict(collect_evidence(REPO_ROOT))
        present["branch_closure_recorded"] = False
        report = evaluate_bundle(EvidenceBundle(present=present))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-8", report.failed_criteria)

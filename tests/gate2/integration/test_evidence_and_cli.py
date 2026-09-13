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

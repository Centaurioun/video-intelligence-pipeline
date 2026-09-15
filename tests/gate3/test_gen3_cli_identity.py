"""The shipped CLI consumes the runner's persisted attempt identity (Spec §19.3)."""
import inspect
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "make-gate3-receipt.py"


class TestNoHardcodedAttempt(unittest.TestCase):
    def test_receipt_attempt_literal_is_absent(self):
        src = CLI.read_text()
        self.assertNotIn("'receipt-attempt'", src)
        self.assertNotIn('"receipt-attempt"', src)

    def test_cli_reads_the_manifest_attempt(self):
        src = CLI.read_text()
        self.assertIn("attempt_id", src)
        self.assertIn("run-manifest", src) or self.assertIn("manifest", src)


class TestIdentityIsReadNotInvented(unittest.TestCase):
    def test_manifest_identity_errors_uses_the_manifest_attempt(self):
        from gate3.receipt import manifest_identity_errors
        manifest = {"run_id": "r", "attempt_id": "runner-att-1",
                    "idempotency_key": "k", "input_revision_refs": ["c" * 40],
                    "tool_runtime_observations": {}, "output_artifact_digests": [],
                    "failures": [], "resource_evidence_ref": "x"}
        self.assertEqual(
            manifest_identity_errors(manifest, candidate_sha="c" * 40,
                                     expected_verifier_attempt_id="runner-att-1"),
            [],
        )
        self.assertTrue(
            manifest_identity_errors(manifest, candidate_sha="c" * 40,
                                     expected_verifier_attempt_id="receipt-attempt")
        )


if __name__ == "__main__":
    unittest.main()

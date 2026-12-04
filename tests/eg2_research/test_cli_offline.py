"""Offline CLI acceptance tests via subprocess into TemporaryDirectory."""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eg2_research.synthetic_fixtures import build_m2_synthetic_fixture_suite


REPO_ROOT = Path(__file__).resolve().parents[2]


def _json_ready(obj: object) -> object:
    if isinstance(obj, Fraction):
        return {"numerator": obj.numerator, "denominator": obj.denominator}
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: _json_ready(v) for k, v in asdict(obj).items()}
    if isinstance(obj, dict):
        return {str(k): _json_ready(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_ready(v) for v in obj]
    return obj


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'experiments'}"
    return subprocess.run(
        [sys.executable, "-m", "eg2_research.cli", *args],
        cwd=str(REPO_ROOT),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class TestCLIOffline(unittest.TestCase):
    """Verify all eg2_research.cli offline subcommands work without network or models."""

    def test_verify_m2_fixtures_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            proc = _run_cli("verify-m2-fixtures", "--output-dir", tmpdir, "--seed", "20261204")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            out_files = list(Path(tmpdir).glob("*.json"))
            self.assertTrue(out_files, f"Expected JSON receipt in {tmpdir}, stdout={proc.stdout}")

    def test_ft0_dry_run_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            proc = _run_cli("ft0-dry-run", "--output-dir", tmpdir)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue((Path(tmpdir) / "ft0_dry_run_receipt.json").is_file())
            self.assertTrue((Path(tmpdir) / "ft0_authorization_request.md").is_file())

    def test_evaluate_arms_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            proc = _run_cli("evaluate-arms", "--output-dir", tmpdir)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            out_files = list(Path(tmpdir).glob("*.json"))
            self.assertTrue(out_files, f"Expected evaluation JSON report in {tmpdir}, stdout={proc.stdout}")
            combined = " ".join(p.read_text(encoding="utf-8") for p in out_files)
            self.assertIn("B0", combined)
            self.assertIn("B1", combined)

    def test_validate_dataset_cli_accepts_valid_and_rejects_invalid_bundle(self) -> None:
        suite = build_m2_synthetic_fixture_suite(seed=20261204)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_bundle_path = tmp / "valid_bundle.json"
            valid_out_path = tmp / "valid_report.json"
            valid_bundle_path.write_text(json.dumps(_json_ready(suite.bundle)), encoding="utf-8")

            proc_ok = _run_cli(
                "validate-dataset",
                "--bundle",
                str(valid_bundle_path),
                "--require-training-rights",
                "--output",
                str(valid_out_path),
            )
            self.assertEqual(proc_ok.returncode, 0, msg=proc_ok.stderr)
            self.assertTrue(valid_out_path.is_file())
            rep_ok = json.loads(valid_out_path.read_text(encoding="utf-8"))
            self.assertTrue(rep_ok["valid"])

            # Flip human_gold_accepted=True on synthetic_only=True -> must fail closed (non-zero exit)
            bad_dict = _json_ready(suite.bundle)
            assert isinstance(bad_dict, dict)
            bad_dict["human_gold_accepted"] = True
            bad_bundle_path = tmp / "bad_bundle.json"
            bad_out_path = tmp / "bad_report.json"
            bad_bundle_path.write_text(json.dumps(bad_dict), encoding="utf-8")

            proc_bad = _run_cli(
                "validate-dataset",
                "--bundle",
                str(bad_bundle_path),
                "--output",
                str(bad_out_path),
            )
            self.assertNotEqual(proc_bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()

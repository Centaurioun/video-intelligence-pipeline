"""Synthetic checks for the preserved prototype's fail-closed entry points."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MESSAGE = "VIP historical prototype is quarantined"


def sanitized_environment() -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", ""),
        "CI": "1",
        # Use the historical variable name with a synthetic marker only.
        "GEMINI_API_KEY": "SYNTHETIC_NOT_A_PROVIDER_KEY",
        "VIP_TEST_SYNTHETIC_CREDENTIAL": "SYNTHETIC_NOT_A_PROVIDER_KEY",
    }


class QuarantineTests(unittest.TestCase):
    def test_package_entry_points_fail_closed(self) -> None:
        if shutil.which("npm", path=sanitized_environment()["PATH"]) is None:
            self.skipTest("npm is unavailable; no package-registry access is attempted")

        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        for command in ("dev", "build", "preview"):
            with self.subTest(command=command):
                result = subprocess.run(
                    ["npm", "run", command],
                    cwd=ROOT,
                    env=sanitized_environment(),
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=10,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(MESSAGE, result.stdout + result.stderr)
                self.assertIn("node -e", package["scripts"][command])

    def test_vite_configuration_has_no_browser_credential_injection(self) -> None:
        config = (ROOT / "vite.config.ts").read_text(encoding="utf-8")
        self.assertIn("throw new Error(quarantineMessage)", config)
        self.assertNotIn("loadEnv", config)
        self.assertNotIn("GEMINI_API_KEY", config)
        self.assertNotIn("process.env.API_KEY", config)
        self.assertNotIn("define:", config)

    def test_fail_closed_build_creates_or_modifies_no_resources(self) -> None:
        if shutil.which("npm", path=sanitized_environment()["PATH"]) is None:
            self.skipTest("npm is unavailable; no package-registry access is attempted")

        with tempfile.TemporaryDirectory(prefix="vip-b-quarantine-") as temp_dir:
            fixture_root = Path(temp_dir)
            shutil.copy2(ROOT / "package.json", fixture_root / "package.json")
            shutil.copy2(ROOT / "vite.config.ts", fixture_root / "vite.config.ts")
            dist = fixture_root / "dist"
            result = subprocess.run(
                ["npm", "run", "build"],
                cwd=fixture_root,
                env=sanitized_environment(),
                capture_output=True,
                text=True,
                check=False,
                timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(MESSAGE, result.stdout + result.stderr)
            artifacts = (
                {
                    p.relative_to(dist): p.read_bytes()
                    for p in dist.rglob("*")
                    if p.is_file()
                }
                if dist.exists()
                else {}
            )
            self.assertEqual(artifacts, {})
            self.assertNotIn(
                "SYNTHETIC_NOT_A_PROVIDER_KEY", result.stdout + result.stderr
            )


if __name__ == "__main__":
    unittest.main()

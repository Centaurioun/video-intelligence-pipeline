import re
import unittest
from pathlib import Path

from scripts.ci.run_travis_synthetic_suites import PRESERVED_HISTORY_COMMITS


ROOT = Path(__file__).resolve().parents[2]


class TravisConfigurationTests(unittest.TestCase):
    def test_matrix_dependencies_environment_and_branch_scope(self):
        config = (ROOT / ".travis.yml").read_text()
        self.assertIn("depth: false", config)
        self.assertRegex(config, r'(?m)^python:\n  - "3\.11"\n  - "3\.14"$')
        expected = (
            "dist: noble",
            "arch: amd64",
            "depth: false",
            "- main",
            "- /^ci\\/travis-/",
            "- python -m pip install -r requirements/gate0.lock",
            "PYTHONPATH=src:experiments:scripts",
            "python scripts/ci/run_travis_synthetic_suites.py",
        )
        for item in expected:
            with self.subTest(item=item):
                self.assertIn(item, config)
        self.assertIn(
            "- python -m pip install 'jsonschema==4.26.0' 'numpy>=2.3,<3' 'pillow>=11.1,<13'",
            config,
        )
        self.assertNotIn("allow_failures", config)

    def test_full_depth_and_exact_preserved_history_ref_are_guarded(self):
        config = (ROOT / ".travis.yml").read_text()
        runner = (ROOT / "scripts/ci/run_travis_synthetic_suites.py").read_text()
        self.assertIn(
            "git fetch --no-tags origin refs/heads/archive/history/branch-preservation-v3-20261008:",
            config,
        )
        self.assertIn("python scripts/ci/verify_travis_history.py", config)
        for commit in PRESERVED_HISTORY_COMMITS:
            self.assertIn(commit, runner)

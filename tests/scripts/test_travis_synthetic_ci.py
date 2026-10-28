import contextlib
import io
import subprocess
import unittest
from pathlib import Path

from scripts.ci.run_travis_synthetic_suites import (
    PRESERVED_HISTORY_COMMITS,
    SUITES,
    run_suites,
    verify_preserved_history,
)


ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = {
    "synthetic-smoke": ".github/workflows/python-synthetic-smoke.yml",
    "gate0-d1": ".github/workflows/gate0-d1-integrated-regressions.yml",
    "gate0-broad": ".github/workflows/gate0-broad-synthetic-regressions.yml",
    "gate2-report": ".github/workflows/gate2-receipt-report-regressions.yml",
}


def selectors_from_workflow(path: Path) -> tuple[str, ...]:
    lines = path.read_text().splitlines()
    selectors = []
    collecting = False
    for line in lines:
        stripped = line.strip()
        if "python -m pytest -q \\" in line:
            collecting = True
            continue
        if collecting:
            if stripped.startswith("tests/"):
                selectors.append(stripped.rstrip("\\").strip())
                continue
            collecting = False
        if "python -m pytest -q tests/" in line:
            command = line.split("python -m pytest -q", 1)[1].strip()
            selectors.extend(command.split())
    return tuple(selectors)


class TravisSyntheticCITests(unittest.TestCase):
    def test_travis_configuration_preserves_versions_dependencies_and_scope(self):
        config = (ROOT / ".travis.yml").read_text()
        self.assertRegex(config, r"(?m)^python:\n  - \"3\.11\"\n  - \"3\.14\"$")
        self.assertIn("dist: noble", config)
        self.assertIn("arch: amd64", config)
        self.assertIn("depth: false", config)
        self.assertIn("- main", config)
        self.assertIn("- /^ci\\/travis-/", config)
        self.assertIn("- python -m pip install -r requirements/gate0.lock", config)
        self.assertIn(
            "- python -m pip install 'jsonschema==4.26.0' 'numpy>=2.3,<3' 'pillow>=11.1,<13'",
            config,
        )
        self.assertIn("PYTHONPATH=src:experiments:scripts", config)
        self.assertIn("python scripts/ci/run_travis_synthetic_suites.py", config)
        self.assertNotIn("allow_failures", config)

    def test_travis_fetches_the_preserved_ref_and_guards_both_exact_objects(self):
        config = (ROOT / ".travis.yml").read_text()
        runner = (ROOT / "scripts/ci/run_travis_synthetic_suites.py").read_text()
        self.assertIn(
            "git fetch --no-tags origin refs/heads/archive/history/branch-preservation-v3-20261008:",
            config,
        )
        for commit in PRESERVED_HISTORY_COMMITS:
            self.assertIn(commit, runner)
        self.assertIn("python scripts/ci/verify_travis_history.py", config)

    def test_every_actions_workflow_selector_list_is_preserved_per_travis_suite(self):
        self.assertEqual(set(SUITES), set(WORKFLOWS))
        for suite_name, workflow_path in WORKFLOWS.items():
            with self.subTest(suite=suite_name):
                self.assertEqual(
                    tuple(SUITES[suite_name]),
                    selectors_from_workflow(ROOT / workflow_path),
                )

    def test_each_source_workflow_covers_both_original_python_versions(self):
        for workflow_path in WORKFLOWS.values():
            source = (ROOT / workflow_path).read_text()
            self.assertIn("python-version: ['3.11', '3.14']", source)

    def test_failed_suite_does_not_skip_later_suites_and_fails_overall(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            if tuple(command[0:3]) == ("git", "cat-file", "-e"):
                return subprocess.CompletedProcess(command, 0)
            self.assertEqual(kwargs["env"]["PYTHONPATH"], "src:experiments:scripts")
            status = 7 if "tests/gate3/test_fvs_synthetic.py" in command else 0
            return subprocess.CompletedProcess(command, status)

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_suites(run=fake_run, python_executable="python3.11")

        self.assertEqual(result, 1)
        suite_calls = [call for call in calls if tuple(call[1:3]) == ("-m", "pytest")]
        self.assertEqual(len(suite_calls), 4)
        self.assertIn("synthetic-smoke: FAIL (exit 7)", output.getvalue())
        self.assertIn("gate2-report: PASS", output.getvalue())
        self.assertIn("Overall result: FAIL", output.getvalue())

    def test_missing_preserved_history_fails_before_any_suite_runs(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 1)

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_suites(run=fake_run, python_executable="python3.11")

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), len(PRESERVED_HISTORY_COMMITS))
        self.assertFalse(any(tuple(call[1:3]) == ("-m", "pytest") for call in calls))
        self.assertIn("FAIL: required preserved Git history is unavailable", output.getvalue())

    def test_history_guard_matches_type_agnostic_git_object_contract(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(tuple(command))
            return subprocess.CompletedProcess(command, 0)

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(verify_preserved_history(run=fake_run))
        self.assertEqual(
            calls,
            [("git", "cat-file", "-e", commit) for commit in PRESERVED_HISTORY_COMMITS],
        )

    def test_success_requires_both_historical_objects_and_all_four_suites(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0)

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_suites(run=fake_run, python_executable="python3.14")

        self.assertEqual(result, 0)
        self.assertEqual(sum(tuple(call[1:3]) == ("-m", "pytest") for call in calls), 4)
        self.assertIn("Overall result: PASS", output.getvalue())


if __name__ == "__main__":
    unittest.main()

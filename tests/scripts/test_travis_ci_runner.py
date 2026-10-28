import contextlib
import io
import subprocess
import unittest

from scripts.ci.run_travis_synthetic_suites import (
    PRESERVED_HISTORY_COMMITS,
    run_suites,
    verify_preserved_history,
)


class FakeExecutor:
    def __init__(self, missing_history=False, failing_selector=None):
        self.missing_history = missing_history
        self.failing_selector = failing_selector
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append(tuple(command))
        if tuple(command[0:3]) == ("git", "cat-file", "-e"):
            status = 1 if self.missing_history else 0
        else:
            assert kwargs["env"]["PYTHONPATH"] == "src:experiments:scripts"
            status = int(
                self.failing_selector is not None and self.failing_selector in command
            ) * 7
        return subprocess.CompletedProcess(command, status)

    @property
    def suite_calls(self):
        return [call for call in self.calls if call[1:3] == ("-m", "pytest")]


def capture_run(executor, python):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = run_suites(run=executor, python_executable=python)
    return status, output.getvalue()


class TravisRunnerTests(unittest.TestCase):
    def test_suite_failure_does_not_skip_later_suites_and_fails_build(self):
        executor = FakeExecutor(failing_selector="tests/gate3/test_fvs_synthetic.py")
        status, output = capture_run(executor, "python3.11")
        self.assertEqual(status, 1)
        self.assertEqual(len(executor.suite_calls), 4)
        self.assertIn("synthetic-smoke: FAIL (exit 7)", output)
        self.assertIn("gate2-report: PASS", output)
        self.assertIn("Overall result: FAIL", output)

    def test_missing_history_prevents_every_suite(self):
        executor = FakeExecutor(missing_history=True)
        status, output = capture_run(executor, "python3.11")
        self.assertEqual(status, 2)
        self.assertEqual(len(executor.calls), len(PRESERVED_HISTORY_COMMITS))
        self.assertEqual(executor.suite_calls, [])
        self.assertIn("FAIL: required preserved Git history is unavailable", output)

    def test_success_requires_history_and_all_four_suites(self):
        executor = FakeExecutor()
        status, output = capture_run(executor, "python3.14")
        self.assertEqual(status, 0)
        self.assertEqual(len(executor.suite_calls), 4)
        self.assertIn("Overall result: PASS", output)

    def test_history_uses_exact_type_agnostic_git_object_checks(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(tuple(command))
            return subprocess.CompletedProcess(command, 0)

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(verify_preserved_history(run=fake_run))
        expected = [("git", "cat-file", "-e", commit) for commit in PRESERVED_HISTORY_COMMITS]
        self.assertEqual(calls, expected)

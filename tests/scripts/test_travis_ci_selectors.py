import re
import unittest
from pathlib import Path

from scripts.ci.run_travis_synthetic_suites import SUITES


ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = {
    "synthetic-smoke": ".github/workflows/python-synthetic-smoke.yml",
    "gate0-d1": ".github/workflows/gate0-d1-integrated-regressions.yml",
    "gate0-broad": ".github/workflows/gate0-broad-synthetic-regressions.yml",
    "gate2-report": ".github/workflows/gate2-receipt-report-regressions.yml",
}
SELECTOR_LINE = re.compile(
    r"(?m)^[ \t]*(?:(?:run:[ \t]*)?python -m pytest -q[ \t]*)?(tests/[^\s\\]+)[ \t]*\\?[ \t]*$"
)


def selectors_from_workflow(path: Path) -> tuple[str, ...]:
    return tuple(SELECTOR_LINE.findall(path.read_text()))


class TravisSelectorTests(unittest.TestCase):
    def test_all_source_selectors_are_preserved(self):
        self.assertEqual(set(SUITES), set(WORKFLOWS))
        for suite, workflow in WORKFLOWS.items():
            with self.subTest(suite=suite):
                self.assertEqual(SUITES[suite], selectors_from_workflow(ROOT / workflow))

    def test_every_source_workflow_covers_python_311_and_314(self):
        for workflow in WORKFLOWS.values():
            source = (ROOT / workflow).read_text()
            self.assertIn("python-version: ['3.11', '3.14']", source)

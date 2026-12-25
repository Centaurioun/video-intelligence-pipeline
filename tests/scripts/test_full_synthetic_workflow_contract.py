"""Contract tests for pytest strict-marker config and full-synthetic-regressions.yml."""
from __future__ import annotations

import configparser
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
PYTEST_INI = ROOT / "pytest.ini"
WORKFLOW = ROOT / ".github/workflows/full-synthetic-regressions.yml"


def test_pytest_ini_enforces_strict_markers_and_registers_exclusion_markers() -> None:
    parser = configparser.ConfigParser()
    parser.read(PYTEST_INI, encoding="utf-8")
    assert parser.has_section("pytest")
    addopts = parser.get("pytest", "addopts")
    assert "--strict-markers" in addopts.split()

    markers_raw = parser.get("pytest", "markers")
    marker_names = {
        line.split(":", 1)[0].strip()
        for line in markers_raw.splitlines()
        if line.strip()
    }
    assert {"macos_only", "requires_model", "requires_authentic_media"}.issubset(marker_names)


def test_strict_markers_rejects_unregistered_marker_during_collection(tmp_path: Path) -> None:
    sample = tmp_path / "test_unregistered_marker_probe.py"
    sample.write_text(
        "import pytest\n\n"
        "@pytest.mark.unregistered_typo_marker\n"
        "def test_should_fail_collection():\n"
        "    assert True\n",
        encoding="utf-8",
    )
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-c", str(PYTEST_INI), "--collect-only", "-q", str(sample)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode != 0
    combined = f"{completed.stdout}\n{completed.stderr}"
    assert "unregistered_typo_marker" in combined


def test_full_synthetic_workflow_covers_active_directories_and_guardrails() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    required = (
        "pull_request:",
        "push:",
        "workflow_dispatch:",
        "runs-on: ubuntu-latest",
        "python-version: ['3.11', '3.14']",
        "requirements/gate0.lock",
        "jsonschema==4.26.0",
        "numpy>=2.3,<3",
        "pillow>=11.1,<13",
        "apt-get install -y --no-install-recommends ffmpeg",
        '-m "not macos_only and not requires_model and not requires_authentic_media"',
        "tests/gate1",
        "tests/retrieval_quality",
        "tests/scripts",
        "tests/vip_controller",
        "tests/vip_fvs",
        "native/source-authority",
        "scripts/verify-workspace.sh",
    )
    missing = [item for item in required if item not in text]
    assert not missing, f"full-synthetic-regressions.yml missing required elements: {missing}"

    for forbidden in ("--ignore=", "continue-on-error", "tests/gate3"):
        # Allow commenting on why tests/gate3 is excluded, but never pass it as a pytest target.
        non_comment_lines = "\n".join(
            line for line in text.splitlines() if not line.lstrip().startswith("#")
        )
        assert forbidden not in non_comment_lines, f"forbidden token in workflow commands: {forbidden}"

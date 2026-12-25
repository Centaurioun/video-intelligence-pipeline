"""Workflow-contract and behavioral tests for CI FFmpeg provisioning and skip guard."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
ACTION_PATH = ROOT / ".github/actions/ensure-ffmpeg/action.yml"
VIP_WORKFLOW_PATH = ROOT / ".github/workflows/vip-mega-goal-synthetic.yml"
GATE0_WORKFLOW_PATH = ROOT / ".github/workflows/gate0-broad-synthetic-regressions.yml"
FORBIDDEN_TOKENS = ("continue-on-error", "xfail", "if [ -f", "|| true", "--ignore=")


def _read_text(path: Path) -> str:
    assert path.is_file(), f"Required workflow/action file missing: {path}"
    return path.read_text(encoding="utf-8")


def _assert_no_forbidden_tokens(text: str, label: str) -> None:
    for token in FORBIDDEN_TOKENS:
        assert token not in text, f"Forbidden token {token!r} found in {label}"


def _subprocess_env(*, require_ffmpeg: bool, path_value: str) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = path_value
    env["PYTHONPATH"] = os.pathsep.join(
        (str(ROOT / "src"), str(ROOT / "experiments"), str(ROOT / "scripts"))
    )
    if require_ffmpeg:
        env["VIP_REQUIRE_FFMPEG"] = "1"
    else:
        env.pop("VIP_REQUIRE_FFMPEG", None)
    return env


def _make_stub_tool(directory: Path, name: str) -> Path:
    tool = directory / name
    tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    tool.chmod(0o755)
    return tool


def test_ensure_ffmpeg_composite_action_contract() -> None:
    text = _read_text(ACTION_PATH)
    _assert_no_forbidden_tokens(text, str(ACTION_PATH))
    required = (
        "using: composite",
        "shell: bash",
        "set -euo pipefail",
        "command -v ffmpeg",
        "command -v ffprobe",
        "apt-get update",
        "apt-get install -y ffmpeg",
    )
    missing = [token for token in required if token not in text]
    assert not missing, f"ensure-ffmpeg action missing required directives: {missing}"


def test_vip_mega_goal_workflow_provisions_ffmpeg_and_enforces_skip_guard() -> None:
    text = _read_text(VIP_WORKFLOW_PATH)
    _assert_no_forbidden_tokens(text, str(VIP_WORKFLOW_PATH))
    assert "python-version: ['3.11', '3.14']" in text
    assert "uses: ./.github/actions/ensure-ffmpeg" in text
    assert "VIP_REQUIRE_FFMPEG: '1'" in text
    assert "python -m pytest -q -rs" in text
    assert text.index("uses: ./.github/actions/ensure-ffmpeg") < text.index("python -m pytest")


def test_gate0_broad_workflow_provisions_ffmpeg_and_enforces_skip_guard() -> None:
    text = _read_text(GATE0_WORKFLOW_PATH)
    _assert_no_forbidden_tokens(text, str(GATE0_WORKFLOW_PATH))
    assert "python-version: ['3.11', '3.14']" in text
    assert "fetch-depth: 0" in text
    assert "git cat-file -e d3d7a4611e375317e651049bceb345fe0d879744" in text
    assert "git cat-file -e bf7e68e856cc64ddc5ca86be8172331320f77e74" in text
    assert "uses: ./.github/actions/ensure-ffmpeg" in text
    assert "VIP_REQUIRE_FFMPEG: '1'" in text
    assert "python -m pytest -q -rs tests/gate0" in text
    assert text.index("uses: ./.github/actions/ensure-ffmpeg") < text.index("python -m pytest")


def test_ci_skip_guard_fails_closed_when_ffmpeg_missing(tmp_path: Path) -> None:
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-rs",
            "tests/gate0/media/test_bounded_process.py::test_measure_tool_on_real_ffprobe_is_stable_and_digest_bound",
        ],
        cwd=ROOT,
        env=_subprocess_env(require_ffmpeg=True, path_value=str(empty_bin)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    combined = proc.stdout + proc.stderr
    assert "VIP_REQUIRE_FFMPEG=1" in combined
    assert "ffmpeg" in combined
    assert "ffprobe" in combined


def test_ci_skip_guard_fails_closed_on_unexpected_skip_even_with_tools_present(tmp_path: Path) -> None:
    stub_bin = tmp_path / "stub-bin"
    stub_bin.mkdir()
    _make_stub_tool(stub_bin, "ffmpeg")
    _make_stub_tool(stub_bin, "ffprobe")

    dummy_test = tmp_path / "test_unexpected_skip.py"
    dummy_test.write_text(
        "import pytest\n\ndef test_skips() -> None:\n    pytest.skip('unexpected skip')\n",
        encoding="utf-8",
    )
    env = _subprocess_env(require_ffmpeg=True, path_value=str(stub_bin))
    env["PYTHONPATH"] = os.pathsep.join((str(ROOT), env["PYTHONPATH"]))
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-rs",
            "-p",
            "conftest",
            str(dummy_test),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 1, combined
    assert "VIP_REQUIRE_FFMPEG skip guard" in combined
    assert "unexpected skip" in combined


def test_local_run_without_ci_flag_skips_ffmpeg_test_cleanly(tmp_path: Path) -> None:
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-rs",
            "tests/gate0/media/test_bounded_process.py::test_measure_tool_on_real_ffprobe_is_stable_and_digest_bound",
        ],
        cwd=ROOT,
        env=_subprocess_env(require_ffmpeg=False, path_value=str(empty_bin)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "1 skipped" in proc.stdout

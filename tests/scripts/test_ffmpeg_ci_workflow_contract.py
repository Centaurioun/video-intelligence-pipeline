"""Workflow-contract and behavioral tests for CI FFmpeg provisioning and skip guard."""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ACTION_PATH = ROOT / ".github/actions/ensure-ffmpeg/action.yml"
VIP_WORKFLOW_PATH = ROOT / ".github/workflows/vip-mega-goal-synthetic.yml"
GATE0_WORKFLOW_PATH = ROOT / ".github/workflows/gate0-broad-synthetic-regressions.yml"
ACTIVE_SYNTHETIC_WORKFLOW_PATH = ROOT / ".github/workflows/active-synthetic-regressions.yml"
SMOKE_WORKFLOW_PATH = ROOT / ".github/workflows/python-synthetic-smoke.yml"
FORBIDDEN_TOKENS = ("continue-on-error", "xfail", "if [ -f", "|| true", "--ignore=")
FFPROBE_REAL_TEST = (
    "tests/gate0/media/test_bounded_process.py"
    "::test_measure_tool_on_real_ffprobe_is_stable_and_digest_bound"
)


def _read_text(path: Path) -> str:
    assert path.is_file(), f"Required workflow/action file missing: {path}"
    return path.read_text(encoding="utf-8")


def _assert_no_forbidden_tokens(text: str, label: str) -> None:
    for token in FORBIDDEN_TOKENS:
        assert token not in text, f"Forbidden token {token!r} found in {label}"


def _assert_contains_all(text: str, required: tuple[str, ...], label: str) -> None:
    missing = [token for token in required if token not in text]
    assert not missing, f"{label} missing required content: {missing}"


def _subprocess_env(
    *,
    require_ffmpeg: bool,
    path_value: str,
    forbid_ffmpeg_skips: bool = False,
) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = path_value
    env["PYTHONPATH"] = os.pathsep.join(
        (str(ROOT / "src"), str(ROOT / "experiments"), str(ROOT / "scripts"))
    )
    if require_ffmpeg:
        env["VIP_REQUIRE_FFMPEG"] = "1"
    else:
        env.pop("VIP_REQUIRE_FFMPEG", None)
    if forbid_ffmpeg_skips:
        env["VIP_FORBID_FFMPEG_SKIPS"] = "1"
    else:
        env.pop("VIP_FORBID_FFMPEG_SKIPS", None)
    return env


def _run_pytest(args: list[str], *, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rs", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _make_stub_tool(directory: Path, name: str) -> Path:
    tool = directory / name
    tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    tool.chmod(0o755)
    return tool


def _make_stub_bin(tmp_path: Path) -> Path:
    stub_bin = tmp_path / "stub-bin"
    stub_bin.mkdir()
    for tool in ("ffmpeg", "ffprobe"):
        _make_stub_tool(stub_bin, tool)
    return stub_bin


@dataclass(frozen=True)
class _GuardCase:
    files: dict[str, str]
    require_ffmpeg: bool
    expected_rc: int
    expected_tokens: tuple[str, ...]
    forbidden_tokens: tuple[str, ...] = ()
    forbid_ffmpeg_skips: bool = False
    with_stub_tools: bool = True


def _run_guard_probe(tmp_path: Path, case: _GuardCase) -> subprocess.CompletedProcess[str]:
    bin_dir = _make_stub_bin(tmp_path) if case.with_stub_tools else (tmp_path / "empty-bin")
    bin_dir.mkdir(exist_ok=True)
    targets: list[str] = []
    for filename, content in case.files.items():
        path = tmp_path / filename
        path.write_text(content, encoding="utf-8")
        targets.append(str(path))
    env = _subprocess_env(
        require_ffmpeg=case.require_ffmpeg,
        forbid_ffmpeg_skips=case.forbid_ffmpeg_skips,
        path_value=str(bin_dir),
    )
    env["PYTHONPATH"] = os.pathsep.join((str(ROOT), env["PYTHONPATH"]))
    return _run_pytest(["-p", "conftest", *targets], env=env)


def _assert_guard_case(tmp_path: Path, case: _GuardCase) -> None:
    proc = _run_guard_probe(tmp_path, case)
    combined = proc.stdout + proc.stderr
    assert proc.returncode == case.expected_rc, combined
    _assert_contains_all(combined, case.expected_tokens, "pytest output")
    for token in case.forbidden_tokens:
        assert token not in combined, f"Unexpected token {token!r} in pytest output:\n{combined}"


def test_ensure_ffmpeg_composite_action_contract() -> None:
    text = _read_text(ACTION_PATH)
    _assert_no_forbidden_tokens(text, str(ACTION_PATH))
    required = (
        "using: composite",
        "actions/cache@v4",
        "shell: bash",
        "set -euo pipefail",
        "command -v ffmpeg",
        "command -v ffprobe",
        "timeout ",
        "Acquire::Retries=3",
        "archive.ubuntu.com",
        "apt-get update",
        "apt-get install -y ffmpeg",
        "ffmpeg -version",
        "ffprobe -version",
    )
    _assert_contains_all(text, required, str(ACTION_PATH))


@pytest.mark.parametrize(
    ("workflow_path", "section_marker", "extra_directives"),
    [
        (VIP_WORKFLOW_PATH, None, ("python -m pytest -q -rs",)),
        (
            GATE0_WORKFLOW_PATH,
            None,
            (
                "fetch-depth: 0",
                "git cat-file -e d3d7a4611e375317e651049bceb345fe0d879744",
                "git cat-file -e bf7e68e856cc64ddc5ca86be8172331320f77e74",
                "python -m pytest -q -rs tests/gate0",
            ),
        ),
        (
            ACTIVE_SYNTHETIC_WORKFLOW_PATH,
            "  linux-synthetic-media:\n",
            ('python -m pytest -q -rs "${shard_tests[@]}"',),
        ),
        (
            SMOKE_WORKFLOW_PATH,
            None,
            ("python -m pytest -q",),
        ),
    ],
    ids=("vip-mega-goal", "gate0-broad", "active-synthetic-media", "python-synthetic-smoke"),
)
def test_workflow_provisions_ffmpeg_and_enforces_skip_guard(
    workflow_path: Path,
    section_marker: str | None,
    extra_directives: tuple[str, ...],
) -> None:
    text = _read_text(workflow_path)
    _assert_no_forbidden_tokens(text, str(workflow_path))
    scoped = text
    if section_marker is not None:
        assert section_marker in text, f"{workflow_path} missing section {section_marker!r}"
        scoped = text.split(section_marker, 1)[1]
    required = (
        "python-version: ['3.11', '3.14']",
        "uses: ./.github/actions/ensure-ffmpeg",
        "VIP_REQUIRE_FFMPEG: '1'",
        *extra_directives,
    )
    _assert_contains_all(scoped, required, str(workflow_path))
    assert scoped.index("uses: ./.github/actions/ensure-ffmpeg") < scoped.index("python -m pytest")


def test_active_synthetic_fast_reports_skips_without_requiring_ffmpeg() -> None:
    text = _read_text(ACTIVE_SYNTHETIC_WORKFLOW_PATH)
    _assert_no_forbidden_tokens(text, str(ACTIVE_SYNTHETIC_WORKFLOW_PATH))
    fast_marker = "  linux-synthetic-fast:\n"
    media_marker = "  linux-synthetic-media:\n"
    assert fast_marker in text and media_marker in text
    fast_section = text.split(fast_marker, 1)[1].split(media_marker, 1)[0]
    _assert_contains_all(
        fast_section,
        (
            "python-version: ['3.11', '3.14']",
            "VIP_FORBID_FFMPEG_SKIPS: '1'",
            'python -m pytest -q -rs "${shard_tests[@]}"',
        ),
        f"{ACTIVE_SYNTHETIC_WORKFLOW_PATH} (linux-synthetic-fast)",
    )
    assert "VIP_REQUIRE_FFMPEG" not in fast_section


def test_python_synthetic_smoke_uses_ensure_ffmpeg_without_inline_apt() -> None:
    text = _read_text(SMOKE_WORKFLOW_PATH)
    _assert_no_forbidden_tokens(text, str(SMOKE_WORKFLOW_PATH))
    assert "uses: ./.github/actions/ensure-ffmpeg" in text
    assert "VIP_FORBID_FFMPEG_SKIPS: '1'" in text
    assert "VIP_REQUIRE_FFMPEG: '1'" in text
    assert "apt-get" not in text
    core_step = "      - name: Run core analyze-local and trusted fixture synthetic smoke tests\n"
    assert core_step in text
    before_core, after_core = text.split(core_step, 1)
    assert "VIP_REQUIRE_FFMPEG: '1'" not in before_core
    assert "VIP_REQUIRE_FFMPEG: '1'" in after_core


def test_active_synthetic_workflow_uses_ensure_ffmpeg_and_skip_summaries() -> None:
    text = _read_text(ACTIVE_SYNTHETIC_WORKFLOW_PATH)
    _assert_no_forbidden_tokens(text, str(ACTIVE_SYNTHETIC_WORKFLOW_PATH))
    _assert_contains_all(
        text,
        (
            "python-version: ['3.11', '3.14']",
            "linux-synthetic-fast:",
            "linux-synthetic-media:",
            "uses: ./.github/actions/ensure-ffmpeg",
            'python -m pytest -q -rs "${shard_tests[@]}"',
        ),
        str(ACTIVE_SYNTHETIC_WORKFLOW_PATH),
    )

    _, after_fast = text.split("  linux-synthetic-fast:", 1)
    fast_section, media_section = after_fast.split("  linux-synthetic-media:", 1)

    for label, section in (
        ("linux-synthetic-fast", fast_section),
        ("linux-synthetic-media", media_section),
    ):
        assert 'python -m pytest -q -rs "${shard_tests[@]}"' in section, (
            f"{label} must pass -rs to pytest"
        )
        assert 'python -m pytest -q "${shard_tests[@]}"' not in section, (
            f"{label} must not omit -rs from pytest"
        )

    assert "uses: ./.github/actions/ensure-ffmpeg" in media_section
    assert "apt-get" not in media_section, (
        "linux-synthetic-media must provision FFmpeg via ensure-ffmpeg instead of inline apt-get"
    )
    assert media_section.index("uses: ./.github/actions/ensure-ffmpeg") < media_section.index(
        'python -m pytest -q -rs "${shard_tests[@]}"'
    )


@pytest.mark.parametrize(
    ("require_ffmpeg", "expect_nonzero", "expected_tokens"),
    [
        (True, True, ("VIP_REQUIRE_FFMPEG=1", "ffmpeg", "ffprobe")),
        (False, False, ("1 skipped",)),
    ],
    ids=("ci-fails-closed", "local-skips-cleanly"),
)
def test_missing_ffmpeg_guard_behavior(
    tmp_path: Path,
    require_ffmpeg: bool,
    expect_nonzero: bool,
    expected_tokens: tuple[str, ...],
) -> None:
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    env = _subprocess_env(require_ffmpeg=require_ffmpeg, path_value=str(empty_bin))
    proc = _run_pytest([FFPROBE_REAL_TEST], env=env)
    combined = proc.stdout + proc.stderr
    assert (proc.returncode != 0) is expect_nonzero, combined
    _assert_contains_all(combined, expected_tokens, "pytest output")


_GUARD_BEHAVIOR_CASES = [
    pytest.param(
        _GuardCase(
            files={
                "test_runtime_skip.py": (
                    "import pytest\n\ndef test_skips() -> None:\n"
                    "    pytest.skip('unexpected runtime skip')\n"
                ),
            },
            require_ffmpeg=True,
            expected_rc=1,
            expected_tokens=("VIP_REQUIRE_FFMPEG skip guard", "unexpected runtime skip"),
        ),
        id="runtime-skip-fails-closed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_setup_skip.py": (
                    "import pytest\n\n@pytest.mark.skip(reason='unexpected setup skip')\n"
                    "def test_marked_skip() -> None:\n    assert True\n"
                ),
            },
            require_ffmpeg=True,
            expected_rc=1,
            expected_tokens=("VIP_REQUIRE_FFMPEG skip guard", "unexpected setup skip"),
        ),
        id="setup-skip-fails-closed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_collection_skip.py": (
                    "import pytest\n"
                    "pytest.skip('unexpected collection skip', allow_module_level=True)\n"
                ),
                "test_passes.py": "def test_ok() -> None:\n    assert True\n",
            },
            require_ffmpeg=True,
            expected_rc=1,
            expected_tokens=(
                "1 passed",
                "VIP_REQUIRE_FFMPEG skip guard",
                "unexpected collection skip",
            ),
        ),
        id="collection-skip-with-passing-test-fails-closed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_xfail.py": (
                    "import pytest\n\n@pytest.mark.xfail(reason='legitimate xfail')\n"
                    "def test_expected_fail() -> None:\n    assert False\n"
                    "def test_ok() -> None:\n    assert True\n"
                ),
            },
            require_ffmpeg=True,
            expected_rc=0,
            expected_tokens=("1 passed", "1 xfailed"),
            forbidden_tokens=("VIP_REQUIRE_FFMPEG skip guard",),
        ),
        id="legitimate-xfail-preserved",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_collection_skip.py": (
                    "import pytest\n"
                    "pytest.skip('local collection skip', allow_module_level=True)\n"
                ),
                "test_passes.py": "def test_ok() -> None:\n    assert True\n",
            },
            require_ffmpeg=False,
            expected_rc=0,
            expected_tokens=("1 passed", "1 skipped"),
            forbidden_tokens=("VIP_REQUIRE_FFMPEG skip guard",),
        ),
        id="guard-disabled-allows-collection-skip",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_collection_skip.py": (
                    "import pytest\n"
                    "pytest.skip('skipped alongside failure', allow_module_level=True)\n"
                ),
                "test_fails.py": "def test_boom() -> None:\n    assert False\n",
            },
            require_ffmpeg=True,
            expected_rc=1,
            expected_tokens=(
                "1 failed",
                "VIP_REQUIRE_FFMPEG skip guard",
                "skipped alongside failure",
            ),
        ),
        id="nonzero-failure-exit-preserved",
    ),
]


@pytest.mark.parametrize("case", _GUARD_BEHAVIOR_CASES)
def test_ci_skip_guard_behavioral_matrix(tmp_path: Path, case: _GuardCase) -> None:
    _assert_guard_case(tmp_path, case)


_FORBID_FFMPEG_SKIP_CASES = [
    pytest.param(
        _GuardCase(
            files={
                "test_ffmpeg_skip.py": (
                    "import pytest\n\ndef test_skips() -> None:\n"
                    "    pytest.skip('ffmpeg not installed')\n"
                ),
            },
            require_ffmpeg=False,
            forbid_ffmpeg_skips=True,
            with_stub_tools=False,
            expected_rc=1,
            expected_tokens=("VIP_FORBID_FFMPEG_SKIPS skip guard", "ffmpeg not installed"),
        ),
        id="runtime-ffmpeg-skip-fails-closed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_ffprobe_collection_skip.py": (
                    "import pytest\n"
                    "pytest.skip('ffprobe unavailable', allow_module_level=True)\n"
                ),
                "test_ok.py": "def test_passes() -> None:\n    assert True\n",
            },
            require_ffmpeg=False,
            forbid_ffmpeg_skips=True,
            with_stub_tools=False,
            expected_rc=1,
            expected_tokens=(
                "1 passed",
                "VIP_FORBID_FFMPEG_SKIPS skip guard",
                "ffprobe unavailable",
            ),
        ),
        id="collection-ffprobe-skip-fails-closed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_platform_skip.py": (
                    "import pytest\n\ndef test_macos() -> None:\n"
                    "    pytest.skip('macOS native only')\n"
                    "def test_ok() -> None:\n    assert True\n"
                ),
            },
            require_ffmpeg=False,
            forbid_ffmpeg_skips=True,
            with_stub_tools=False,
            expected_rc=0,
            expected_tokens=("1 passed", "1 skipped"),
            forbidden_tokens=("VIP_FORBID_FFMPEG_SKIPS skip guard",),
        ),
        id="unrelated-platform-skip-allowed",
    ),
    pytest.param(
        _GuardCase(
            files={
                "test_xfail_ffmpeg.py": (
                    "import pytest\n\n@pytest.mark.xfail(reason='known ffmpeg codec quirk')\n"
                    "def test_expected_fail() -> None:\n    assert False\n"
                ),
            },
            require_ffmpeg=False,
            forbid_ffmpeg_skips=True,
            with_stub_tools=False,
            expected_rc=0,
            expected_tokens=("1 xfailed",),
            forbidden_tokens=("VIP_FORBID_FFMPEG_SKIPS skip guard",),
        ),
        id="legitimate-xfail-allowed",
    ),
]


@pytest.mark.parametrize("case", _FORBID_FFMPEG_SKIP_CASES)
def test_forbid_ffmpeg_skips_behavioral_matrix(
    tmp_path: Path,
    case: _GuardCase,
) -> None:
    _assert_guard_case(tmp_path, case)

"""Tests for the bounded local-media subprocess seam and tool identity.

These cover the safety envelope shared by every measured-media adapter: one
resolved executable, a bounded wall clock, bounded capture, a sanitized
environment, and an explicit observation of nonzero exits.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import time

import pytest

from gate0.identity import SHA256_PATTERN
from gate0.media.proc import (
    ToolError,
    ToolLaunchError,
    ToolNotFound,
    resolve_executable,
    run_bounded,
    sanitized_environment,
)
from gate0.media.tool_identity import measure_tool

PYTHON = sys.executable


def test_resolve_executable_rejects_missing_absolute_path(tmp_path):
    with pytest.raises(ToolNotFound):
        resolve_executable(str(tmp_path / "nope"))


def test_resolve_executable_rejects_unknown_bare_name():
    with pytest.raises(ToolNotFound):
        resolve_executable("gate0-definitely-not-a-tool")


def test_resolve_executable_returns_absolute_path_for_bare_name(tmp_path, monkeypatch):
    # Hermetic by construction: bare-name resolution is exercised against a
    # disposable PATH holding exactly one executable, so the test never
    # depends on ffprobe being installed on the host running the suite.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    executable = bin_dir / "ffprobe"
    executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))

    resolved = resolve_executable("ffprobe")

    assert os.path.isabs(resolved)
    assert resolved == os.path.realpath(str(executable))
    assert os.path.isfile(resolved)
    assert os.access(resolved, os.X_OK)
    # The isolated PATH is the only source of resolution: any other bare name
    # must still fail closed rather than falling back to the host PATH.
    with pytest.raises(ToolNotFound):
        resolve_executable("ffprobe-absent-from-isolated-path")


def test_run_bounded_captures_exact_streams_and_exit_code():
    script = "import sys; sys.stdout.write('out'); sys.stderr.write('err'); raise SystemExit(7)"
    run = run_bounded((PYTHON, "-c", script))
    assert run.exit_code == 7
    assert run.stdout == b"out"
    assert run.stderr == b"err"
    assert run.timed_out is False
    assert run.stdout_truncated is False
    assert run.stderr_truncated is False
    assert run.argv[0] == os.path.realpath(PYTHON)
    assert run.duration_ms >= 0


def test_run_bounded_times_out_and_kills_child():
    started = time.monotonic()
    run = run_bounded((PYTHON, "-c", "import time; time.sleep(30)"), timeout_seconds=0.5)
    assert run.timed_out is True
    assert run.exit_code < 0
    assert time.monotonic() - started < 20


def test_run_bounded_caps_stdout_and_flags_truncation():
    script = "import sys; sys.stdout.write('x' * 100000)"
    run = run_bounded((PYTHON, "-c", script), max_stdout_bytes=128)
    assert len(run.stdout) == 128
    assert run.stdout_truncated is True
    assert run.exit_code == 0


def test_run_bounded_does_not_inherit_ambient_environment(monkeypatch):
    monkeypatch.setenv("GATE0_SECRET_LEAK", "leaked")
    script = (
        "import os, json;"
        "print(json.dumps({k: os.environ.get(k) for k in "
        "('GATE0_SECRET_LEAK', 'LC_ALL', 'LANG', 'TZ')}))"
    )
    run = run_bounded((PYTHON, "-c", script))
    observed = run.stdout_text.strip()
    assert "leaked" not in observed
    assert '"LC_ALL": "C"' in observed
    assert '"TZ": "UTC"' in observed


def test_sanitized_environment_is_pinned_and_overridable():
    environment = sanitized_environment()
    assert environment["LC_ALL"] == "C"
    assert environment["LANG"] == "C"
    assert environment["TZ"] == "UTC"
    assert "GATE0_SECRET_LEAK" not in environment
    assert sanitized_environment({"EXTRA": "1"})["EXTRA"] == "1"


def test_run_bounded_rejects_invalid_bounds(tmp_path):
    with pytest.raises(ToolError):
        run_bounded(())
    with pytest.raises(ToolError):
        run_bounded((PYTHON, "-c", "pass"), timeout_seconds=0)
    with pytest.raises(ToolError):
        run_bounded((PYTHON, "-c", "pass"), max_stdout_bytes=0)


def test_run_bounded_honours_cwd(tmp_path):
    run = run_bounded((PYTHON, "-c", "import os; print(os.getcwd())"), cwd=tmp_path)
    assert run.stdout_text.strip() == str(tmp_path.resolve())


def _script(tmp_path, name, body):
    path = tmp_path / name
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_run_bounded_returns_observation_for_nonzero_exit_and_unbounded_captures(tmp_path):
    failing = _script(tmp_path, "failing.sh", "printf 'boom' >&2; exit 3")
    run = run_bounded((str(failing),))
    assert run.exit_code == 3
    assert run.stderr_text.strip() == "boom"


def test_measure_tool_rejects_missing_executable(tmp_path):
    with pytest.raises(ToolNotFound):
        measure_tool("ffprobe", str(tmp_path / "absent"))


def test_measure_tool_requires_version_output(tmp_path):
    silent = _script(tmp_path, "silent.sh", "exit 0")
    with pytest.raises(ToolError):
        measure_tool("ffprobe", str(silent))


def test_measure_tool_requires_zero_exit(tmp_path):
    failing = _script(tmp_path, "failing-version.sh", "exit 2")
    with pytest.raises(ToolError):
        measure_tool("ffprobe", str(failing))


def test_measure_tool_records_exact_version_identity(tmp_path):
    fake = _script(
        tmp_path,
        "fake-ffprobe.sh",
        "cat <<'EOF'\nffprobe version 9.9.9-fake\nbuilt with whatever\nconfiguration: --enable-fake --disable-real\nEOF",
    )
    identity = measure_tool("ffprobe", str(fake))
    assert identity.role == "ffprobe"
    assert identity.executable == os.path.realpath(str(fake))
    assert identity.version == "ffprobe version 9.9.9-fake"
    assert identity.configuration == "--enable-fake --disable-real"
    assert len(identity.version_stdout_digest) == 64
    assert identity.identity_digest != identity.version_stdout_digest
    again = measure_tool("ffprobe", str(fake))
    assert again.identity_digest == identity.identity_digest
    assert set(identity.to_dict()) == {
        "role", "executable", "version", "configuration",
        "version_stdout_digest", "identity_digest",
    }


@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="ffprobe unavailable")
def test_measure_tool_on_real_ffprobe_is_stable_and_digest_bound():
    first = measure_tool("ffprobe", "ffprobe")
    second = measure_tool("ffprobe", "ffprobe")
    assert first.version.startswith("ffprobe version")
    assert first.configuration
    assert first.identity_digest == second.identity_digest
    assert first.version_stdout_digest == second.version_stdout_digest
    assert re.fullmatch(SHA256_PATTERN, first.identity_digest)

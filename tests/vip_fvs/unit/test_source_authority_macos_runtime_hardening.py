"""Focused tests for macOS helper runtime timeout, env scrubbing, and SIGTERM grace."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys

import pytest

from vip_fvs.source_authority import macos_runtime as macos_runtime_module
from vip_fvs.source_authority.macos import (
    HelperIdentity,
    NativeAuthorityError,
    NativeErrorCode,
)
from vip_fvs.source_authority.macos_runtime import HelperRuntime


IDENTITY = HelperIdentity(
    bundle_identifier="com.example.vip.source-authority",
    team_identifier="A1B2C3D4E5",
)


def _write_executable(path: Path, body: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(0o755)
    return path


def _make_runtime(executable: Path, **overrides) -> HelperRuntime:
    return HelperRuntime(
        executable=executable,
        identity=IDENTITY,
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
        **overrides,
    )


def test_auth2_helper_runtime_rejects_invalid_timeout_configuration(tmp_path: Path):
    helper = _write_executable(tmp_path / "noop-helper", "import sys\nsys.exit(0)\n")
    runtime = _make_runtime(helper)
    with pytest.raises(ValueError):
        replace(runtime, non_interactive_timeout=0.0)
    with pytest.raises(ValueError):
        replace(runtime, interactive_timeout=-1.0)
    with pytest.raises(ValueError):
        replace(runtime, termination_grace_seconds=-0.5)


def test_auth2_invoke_helper_real_process_scrubs_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("DYLD_INSERT_LIBRARIES", "/tmp/injected.dylib")
    monkeypatch.setenv("UNTRUSTED_PARENT_VAR", "leak")
    helper = _write_executable(
        tmp_path / "env-helper",
        "import json, os, sys\n"
        "_ = sys.stdin.buffer.read()\n"
        "sys.stdout.write(json.dumps(dict(os.environ)))\n",
    )
    runtime = _make_runtime(helper)
    completed = macos_runtime_module.invoke_helper(runtime, helper, b"{}")
    child_env = json.loads(completed.stdout.decode("utf-8"))
    assert child_env["PATH"] == "/usr/bin:/bin"
    assert not any(key.startswith("DYLD_") for key in child_env)
    assert "UNTRUSTED_PARENT_VAR" not in child_env


def test_auth2_invoke_helper_sends_sigterm_with_grace_for_cleanup(tmp_path: Path):
    cleanup_marker = tmp_path / "sigterm-cleaned-up"
    graceful_helper = _write_executable(
        tmp_path / "graceful-helper",
        "import pathlib, signal, sys, time\n"
        f"marker = pathlib.Path({str(cleanup_marker)!r})\n"
        "def on_term(_sig, _frame):\n"
        "    marker.write_text('cleaned', encoding='utf-8')\n"
        "    sys.exit(0)\n"
        "signal.signal(signal.SIGTERM, on_term)\n"
        "time.sleep(30)\n",
    )
    graceful_runtime = _make_runtime(
        graceful_helper,
        non_interactive_timeout=0.15,
        termination_grace_seconds=2.0,
    )
    with pytest.raises(NativeAuthorityError) as error:
        macos_runtime_module.invoke_helper(graceful_runtime, graceful_helper, b"{}")
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE
    assert cleanup_marker.read_text(encoding="utf-8") == "cleaned"


def test_auth2_invoke_helper_escalates_to_sigkill_after_grace(tmp_path: Path):
    stubborn_helper = _write_executable(
        tmp_path / "stubborn-helper",
        "import signal, time\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "time.sleep(30)\n",
    )
    stubborn_runtime = _make_runtime(
        stubborn_helper,
        non_interactive_timeout=0.15,
        termination_grace_seconds=0.15,
    )
    with pytest.raises(NativeAuthorityError) as error:
        macos_runtime_module.invoke_helper(stubborn_runtime, stubborn_helper, b"{}")
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE

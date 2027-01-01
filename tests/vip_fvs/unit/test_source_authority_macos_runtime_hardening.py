"""Focused tests for macOS helper runtime timeout, env scrubbing, and SIGTERM grace."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import subprocess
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
_VERIFY_REQUEST = b'{"operation":"verify"}'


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


@pytest.mark.parametrize(
    "request_bytes",
    [
        b'{"operation":[]}',
        b'{"operation":["verify"]}',
        b'{"operation":{}}',
        b'{"operation":{"name":"verify"}}',
        b'{"operation":null}',
        b'{"operation":0}',
        b'{"operation":123}',
        b'{"operation":1.5}',
        b'{"operation":true}',
        b'{"operation":false}',
        b"{}",
    ],
)
def test_auth2_invoke_helper_rejects_malformed_operation_values(
    tmp_path: Path, request_bytes: bytes
):
    calls: list[dict[str, object]] = []

    def runner(argv, **kwargs):
        calls.append({"argv": argv, **kwargs})
        return subprocess.CompletedProcess(argv, 0, b"{}", b"")

    helper = tmp_path / "noop-helper"
    runtime = _make_runtime(helper, runner=runner)
    with pytest.raises(NativeAuthorityError) as default_err:
        macos_runtime_module.invoke_helper(runtime, helper, request_bytes)
    assert default_err.value.code is NativeErrorCode.INVALID_INPUT
    with pytest.raises(NativeAuthorityError) as explicit_err:
        macos_runtime_module.invoke_helper(runtime, helper, request_bytes, timeout=5.0)
    assert explicit_err.value.code is NativeErrorCode.INVALID_INPUT
    assert calls == []


@pytest.mark.parametrize(
    "operation",
    [[], ["verify"], {}, {"name": "verify"}, None, 0, 123, 1.5, True, False],
)
def test_auth2_timeout_for_operation_rejects_non_string_values(
    tmp_path: Path, operation: object
):
    runtime = _make_runtime(tmp_path / "noop-helper")
    with pytest.raises(NativeAuthorityError) as error:
        macos_runtime_module.timeout_for_operation(runtime, operation)
    assert error.value.code is NativeErrorCode.INVALID_INPUT


def test_auth2_invoke_helper_preserves_string_operation_routing_and_malformed_json(
    tmp_path: Path,
):
    calls: list[dict[str, object]] = []

    def runner(argv, **kwargs):
        calls.append({"argv": argv, **kwargs})
        return subprocess.CompletedProcess(argv, 0, b"{}", b"")

    helper = tmp_path / "noop-helper"
    runtime = _make_runtime(
        helper, runner=runner, non_interactive_timeout=7.5, interactive_timeout=45.0
    )
    cases = [
        ("verify", 7.5),
        ("capabilities", 7.5),
        ("sign", 45.0),
        ("enroll", 45.0),
        ("public-key", 45.0),
        ("unsupported-operation", 7.5),
        ("", 7.5),
    ]
    for op, expected_timeout in cases:
        payload = json.dumps({"operation": op}, separators=(",", ":")).encode("utf-8")
        macos_runtime_module.invoke_helper(runtime, helper, payload)
        assert calls[-1]["timeout"] == expected_timeout
        assert calls[-1]["input"] is payload

    before_malformed = len(calls)
    for bad_request in (b"not-json", b"[]", b'"verify"', b"123", b"\xff"):
        with pytest.raises(NativeAuthorityError) as error:
            macos_runtime_module.invoke_helper(runtime, helper, bad_request)
        assert error.value.code is NativeErrorCode.INVALID_INPUT
    assert len(calls) == before_malformed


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
    completed = macos_runtime_module.invoke_helper(runtime, helper, _VERIFY_REQUEST)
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
        macos_runtime_module.invoke_helper(
            graceful_runtime, graceful_helper, _VERIFY_REQUEST
        )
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
        macos_runtime_module.invoke_helper(
            stubborn_runtime, stubborn_helper, _VERIFY_REQUEST
        )
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE

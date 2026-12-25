"""Host, deployment identity, and process boundary for the native helper."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math
import os
from pathlib import Path
import subprocess
import sys
from typing import Callable

from .macos_deployment import root_protected_deployment_path
from .macos_identity import HelperIdentity, check_code_identity
from .macos_protocol import NativeAuthorityError, NativeErrorCode

DEFAULT_NON_INTERACTIVE_TIMEOUT_SECONDS = 10.0
DEFAULT_INTERACTIVE_TIMEOUT_SECONDS = 120.0
DEFAULT_TERMINATION_GRACE_SECONDS = 2.0
INTERACTIVE_OPERATIONS = frozenset({"sign", "enroll"})
_ALLOWED_HELPER_ENV_KEYS = ("HOME", "TERM", "LANG", "LC_CTYPE", "TMPDIR")
_SAFE_MINIMAL_PATH = "/usr/bin:/bin"


@dataclass(frozen=True)
class HelperRuntime:
    executable: str | os.PathLike[str] | None
    identity: HelperIdentity | None
    runner: Callable = subprocess.run
    identity_checker: Callable[[Path, HelperIdentity], bool] | None = None
    deployment_path_checker: Callable[[Path], bool] | None = None
    platform: str = sys.platform
    non_interactive_timeout: float = DEFAULT_NON_INTERACTIVE_TIMEOUT_SECONDS
    interactive_timeout: float = DEFAULT_INTERACTIVE_TIMEOUT_SECONDS
    termination_grace_seconds: float = DEFAULT_TERMINATION_GRACE_SECONDS

    def __post_init__(self) -> None:
        if not math.isfinite(self.non_interactive_timeout) or self.non_interactive_timeout <= 0:
            raise ValueError("non_interactive_timeout must be a positive finite number")
        if not math.isfinite(self.interactive_timeout) or self.interactive_timeout <= 0:
            raise ValueError("interactive_timeout must be a positive finite number")
        if not math.isfinite(self.termination_grace_seconds) or self.termination_grace_seconds < 0:
            raise ValueError("termination_grace_seconds must be a non-negative finite number")


def timeout_for_operation(runtime: HelperRuntime, operation: str) -> float:
    if operation in INTERACTIVE_OPERATIONS:
        return runtime.interactive_timeout
    return runtime.non_interactive_timeout


def _minimal_helper_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    parent = os.environ if source_env is None else source_env
    env = {"PATH": _SAFE_MINIMAL_PATH}
    for key in _ALLOWED_HELPER_ENV_KEYS:
        value = parent.get(key)
        if value:
            env[key] = value
    return env


def _run_helper_process(
    argv: list[str],
    *,
    input: bytes,
    capture_output: bool,
    timeout: float,
    check: bool,
    shell: bool,
    env: dict[str, str],
    termination_grace_seconds: float = DEFAULT_TERMINATION_GRACE_SECONDS,
) -> subprocess.CompletedProcess[bytes]:
    del check  # Helper refusals are returned as non-zero exit codes and decoded by the protocol layer.
    stdout_pipe = subprocess.PIPE if capture_output else None
    stderr_pipe = subprocess.PIPE if capture_output else None
    with subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=stdout_pipe,
        stderr=stderr_pipe,
        shell=shell,
        env=env,
    ) as process:
        try:
            stdout, stderr = process.communicate(input=input, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            process.terminate()
            try:
                stdout, stderr = process.communicate(timeout=termination_grace_seconds)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
            raise subprocess.TimeoutExpired(
                process.args,
                timeout,
                output=stdout,
                stderr=stderr,
            ) from exc
        return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)


def resolve_helper(runtime: HelperRuntime) -> Path:
    if runtime.platform != "darwin":
        raise NativeAuthorityError(NativeErrorCode.UNSUPPORTED_HOST, "macOS Security.framework is unavailable")
    resolved = _resolve_executable(runtime.executable)
    if runtime.identity is None:
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_UNCONFIGURED, "native helper identity is not pinned")
    _validate_deployment(runtime, resolved)
    return resolved


def _resolve_executable(value: str | os.PathLike[str] | None) -> Path:
    if value is None:
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
    executable = Path(value).expanduser().absolute()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
    try:
        return executable.resolve(strict=True)
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable") from exc


def _validate_deployment(runtime: HelperRuntime, resolved: Path) -> None:
    path_checker = runtime.deployment_path_checker or root_protected_deployment_path
    identity_checker = runtime.identity_checker or check_code_identity
    if not path_checker(resolved):
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper deployment path is writable by an untrusted user")
    if not identity_checker(resolved, runtime.identity):
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper code identity is invalid")


def invoke_helper(
    runtime: HelperRuntime,
    executable: Path,
    request: bytes,
    *,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[bytes]:
    effective_timeout = runtime.non_interactive_timeout if timeout is None else timeout
    env = _minimal_helper_env()
    try:
        if runtime.runner is subprocess.run:
            return _run_helper_process(
                [str(executable)],
                input=request,
                capture_output=True,
                timeout=effective_timeout,
                check=False,
                shell=False,
                env=env,
                termination_grace_seconds=runtime.termination_grace_seconds,
            )
        return runtime.runner(
            [str(executable)],
            input=request,
            capture_output=True,
            timeout=effective_timeout,
            check=False,
            shell=False,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper timed out") from exc
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper could not be started") from exc

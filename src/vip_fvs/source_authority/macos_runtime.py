"""Host, deployment identity, and process boundary for the native helper."""
from __future__ import annotations

from dataclasses import dataclass
import math
import os
from pathlib import Path
import subprocess
import sys
from typing import Callable, Mapping

from .macos_deployment import root_protected_deployment_path
from .macos_identity import HelperIdentity, check_code_identity
from .macos_protocol import NativeAuthorityError, NativeErrorCode


DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_INTERACTIVE_TIMEOUT_SECONDS = 120.0
_SAFE_HELPER_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
_ALLOWED_ENV_KEYS = ("HOME", "LANG", "LC_ALL", "LC_CTYPE", "TERM", "TMPDIR", "USER")


@dataclass(frozen=True)
class HelperRuntime:
    executable: str | os.PathLike[str] | None
    identity: HelperIdentity | None
    runner: Callable = subprocess.run
    identity_checker: Callable[[Path, HelperIdentity], bool] | None = None
    deployment_path_checker: Callable[[Path], bool] | None = None
    platform: str = sys.platform
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    interactive_timeout_seconds: float = DEFAULT_INTERACTIVE_TIMEOUT_SECONDS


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


def _build_helper_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    parent = os.environ if source_env is None else source_env
    env: dict[str, str] = {"PATH": _SAFE_HELPER_PATH}
    for key in _ALLOWED_ENV_KEYS:
        value = parent.get(key)
        if value is not None:
            env[key] = value
    return env


def _validate_timeout(timeout: object) -> float:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper timeout must be positive")
    return float(timeout)


def invoke_helper(
    runtime: HelperRuntime,
    executable: Path,
    request: bytes,
    *,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[bytes]:
    effective_timeout = _validate_timeout(runtime.timeout_seconds if timeout is None else timeout)
    try:
        return runtime.runner(
            [str(executable)],
            input=request,
            capture_output=True,
            timeout=effective_timeout,
            check=False,
            shell=False,
            env=_build_helper_env(),
        )
    except subprocess.TimeoutExpired as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper timed out") from exc
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper could not be started") from exc

"""Host, deployment identity, and process boundary for the native helper."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import stat
import subprocess
import sys
from typing import Callable

from .macos_deployment import root_protected_deployment_path
from .macos_identity import HelperIdentity, check_code_identity
from .macos_protocol import NativeAuthorityError, NativeErrorCode


@dataclass(frozen=True)
class HelperRuntime:
    executable: str | os.PathLike[str] | None
    identity: HelperIdentity | None
    runner: Callable = subprocess.run
    identity_checker: Callable[[Path, HelperIdentity], bool] | None = None
    deployment_path_checker: Callable[[Path], bool] | None = None
    platform: str = sys.platform


def resolve_helper(runtime: HelperRuntime) -> Path:
    if runtime.platform != "darwin":
        raise NativeAuthorityError(NativeErrorCode.UNSUPPORTED_HOST, "macOS Security.framework is unavailable")
    resolved = _resolve_executable(runtime.executable, runtime.identity)
    if runtime.identity is None:
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_UNCONFIGURED, "native helper identity is not pinned")
    _validate_deployment(runtime, resolved)
    return resolved


def _resolve_executable(value: str | os.PathLike[str] | None, identity: HelperIdentity | None = None) -> Path:
    if value is None:
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
    executable = Path(value).expanduser().absolute()
    if identity is not None and identity.signer_profile is not None:
        if (identity.path != str(executable) or executable.is_symlink()
                or not executable.is_absolute() or ".." in executable.parts):
            raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper path is not the pinned deployment path")
        try:
            metadata = executable.lstat()
        except OSError as exc:
            raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable") from exc
        if not stat.S_ISREG(metadata.st_mode) or not os.access(executable, os.X_OK):
            raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
        return executable
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
    try:
        return executable.resolve(strict=True)
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable") from exc


def _validate_deployment(runtime: HelperRuntime, resolved: Path) -> None:
    operational_owner_profile = (
        runtime.identity is not None
        and runtime.identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1"
    )
    if operational_owner_profile:
        # Injected seams are reserved for explicit nonproduction legacy fixtures.
        path_checker = root_protected_deployment_path
        identity_checker = check_code_identity
    else:
        path_checker = runtime.deployment_path_checker or root_protected_deployment_path
        identity_checker = runtime.identity_checker or check_code_identity
    if not path_checker(resolved):
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper deployment path is writable by an untrusted user")
    if not identity_checker(resolved, runtime.identity):
        raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper code identity is invalid")


def invoke_helper(runtime: HelperRuntime, executable: Path, request: bytes) -> subprocess.CompletedProcess[bytes]:
    try:
        return runtime.runner(
            [str(executable)],
            input=request,
            capture_output=True,
            timeout=10.0,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper timed out") from exc
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper could not be started") from exc

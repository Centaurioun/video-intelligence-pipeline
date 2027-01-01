"""Host, deployment identity, and process boundary for the native helper."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import selectors
import stat
import subprocess
import sys
import time
from typing import Callable, Mapping

from .macos_deployment import root_protected_deployment_path
from .macos_identity import HelperIdentity, check_code_identity
from .macos_protocol import MAX_RESPONSE_BYTES, NativeAuthorityError, NativeErrorCode

_MAX_STREAM_BYTES = MAX_RESPONSE_BYTES


def _require_request_bytes(value: object) -> bytes:
    if not isinstance(value, bytes):
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request must be bytes")
    return value


def _stop_process(process: subprocess.Popen) -> None:
    """Reap the helper even when an interactive request is interrupted."""
    try:
        process.terminate()
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except ProcessLookupError:
            pass
        process.wait(timeout=1)


def _run_helper(argv, *, input, capture_output, timeout, check, shell, env=None):
    pending = memoryview(_require_request_bytes(input))
    stdout, stderr = bytearray(), bytearray()
    # Keep the controlling terminal available to the helper's /dev/tty prompt.
    process = subprocess.Popen(
        argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        shell=shell, env=_build_helper_env(env),
    )
    try:
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as selector:
            for stream, event, label in (
                (process.stdin, selectors.EVENT_WRITE, "stdin"),
                (process.stdout, selectors.EVENT_READ, "stdout"),
                (process.stderr, selectors.EVENT_READ, "stderr"),
            ):
                os.set_blocking(stream.fileno(), False)
                if label == "stdin" and not pending:
                    stream.close()
                else:
                    selector.register(stream, event, label)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                events = selector.select(min(remaining, 0.05))
                if not events and process.poll() is not None:
                    # Descendants may retain pipe handles after the helper exits.
                    break
                for key, _ in events:
                    stream, label = key.fileobj, key.data
                    if label == "stdin":
                        try:
                            written = os.write(stream.fileno(), pending[:4096])
                            pending = pending[written:]
                        except BlockingIOError:
                            # Readiness can change before the nonblocking write.
                            continue
                        except BrokenPipeError:
                            pending = pending[len(pending):]
                        if pending:
                            continue
                    else:
                        try:
                            chunk = os.read(stream.fileno(), _MAX_STREAM_BYTES + 1)
                        except BlockingIOError:
                            continue
                        if chunk:
                            output = stdout if label == "stdout" else stderr
                            output.extend(chunk)
                            if len(output) > _MAX_STREAM_BYTES:
                                raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper output exceeded the bound")
                            continue
                    selector.unregister(stream)
                    stream.close()
            process.wait(timeout=max(0, deadline - time.monotonic()))
    except BaseException:
        _stop_process(process)
        raise
    finally:
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream is not None:
                stream.close()
    return subprocess.CompletedProcess(argv, process.returncode, bytes(stdout), bytes(stderr))


# Minimal helper environment:
# - PATH is pinned to system directories and never inherited.
# - TERM supports /dev/tty confirmation prompts.
# - LANG / LC_CTYPE preserve UTF-8 locale encoding for terminal/Foundation text.
# - HOME / TMPDIR provide standard macOS user/temp paths for Foundation/Keychain
#   runtime internals; HOME and TMPDIR confer no authority (USER is omitted).
# - All loader and interpreter injection variables (DYLD_*, LD_*, PYTHON*, etc.)
#   are excluded by allowlist even when an explicit env mapping is passed.
_SAFE_HELPER_PATH = "/usr/bin:/bin"
_ALLOWED_ENV_KEYS = ("HOME", "LANG", "LC_CTYPE", "TERM", "TMPDIR")


@dataclass(frozen=True)
class HelperRuntime:
    executable: str | os.PathLike[str] | None
    identity: HelperIdentity | None
    runner: Callable = _run_helper
    identity_checker: Callable[[Path, HelperIdentity], bool] | None = None
    deployment_path_checker: Callable[[Path], bool] | None = None
    platform: str = sys.platform
    non_interactive_timeout: float = 10.0
    interactive_timeout: float = 120.0

    def __post_init__(self) -> None:
        for value in (self.non_interactive_timeout, self.interactive_timeout):
            try:
                valid = type(value) in (int, float) and math.isfinite(value) and value > 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError("helper timeouts must be positive finite numbers")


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


def _build_helper_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    parent = os.environ if source_env is None else source_env
    env: dict[str, str] = {"PATH": _SAFE_HELPER_PATH}
    for key in _ALLOWED_ENV_KEYS:
        value = parent.get(key)
        if isinstance(value, str) and value:
            env[key] = value
    return env


def invoke_helper(runtime: HelperRuntime, executable: Path, request: bytes) -> subprocess.CompletedProcess[bytes]:
    request = _require_request_bytes(request)
    try:
        operation = json.loads(request).get("operation")
    except (ValueError, AttributeError, TypeError):
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request is malformed") from None
    # Public-key lookup may use the helper's authentication context too.
    timeout = runtime.interactive_timeout if operation in ("sign", "enroll", "public-key") else runtime.non_interactive_timeout
    try:
        return runtime.runner(
            [str(executable)],
            input=request,
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper timed out") from exc
    except OSError as exc:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper could not be started") from exc

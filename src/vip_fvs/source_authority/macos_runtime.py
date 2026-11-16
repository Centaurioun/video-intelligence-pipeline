"""Host, deployment identity, and process boundary for the native helper."""
from __future__ import annotations

import ctypes
from ctypes.util import find_library
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Callable

from .macos_protocol import NativeAuthorityError, NativeErrorCode


@dataclass(frozen=True)
class HelperIdentity:
    bundle_identifier: str
    team_identifier: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9.-]+", self.bundle_identifier):
            raise ValueError("invalid helper bundle identifier")
        if not re.fullmatch(r"[A-Z0-9]{10}", self.team_identifier):
            raise ValueError("invalid Apple Team ID")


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


def check_code_identity(path: Path, identity: HelperIdentity) -> bool:
    """Validate Developer ID signature through Security.framework, without shelling out."""
    frameworks = _security_framework()
    return False if frameworks is None else _check_static_code(*frameworks, path, identity)


def _security_framework():
    if sys.platform != "darwin":
        return None
    security_path = find_library("Security")
    core_foundation_path = find_library("CoreFoundation")
    if not security_path or not core_foundation_path:
        return None
    security = ctypes.CDLL(security_path)
    cf = ctypes.CDLL(core_foundation_path)
    c_void_p, c_int32, c_uint32 = ctypes.c_void_p, ctypes.c_int32, ctypes.c_uint32
    cf.CFStringCreateWithCString.argtypes = [c_void_p, ctypes.c_char_p, c_uint32]
    cf.CFStringCreateWithCString.restype = c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
    cf.CFURLCreateFromFileSystemRepresentation.restype = c_void_p
    cf.CFRelease.argtypes = [c_void_p]
    security.SecStaticCodeCreateWithPath.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecStaticCodeCreateWithPath.restype = c_int32
    security.SecRequirementCreateWithString.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecRequirementCreateWithString.restype = c_int32
    security.SecStaticCodeCheckValidity.argtypes = [c_void_p, c_uint32, c_void_p]
    security.SecStaticCodeCheckValidity.restype = c_int32
    return security, cf


def _check_static_code(security, cf, path: Path, identity: HelperIdentity) -> bool:
    url = cf.CFURLCreateFromFileSystemRepresentation(None, os.fsencode(path), len(os.fsencode(path)), False)
    if not url:
        return False
    requirement = _create_requirement(security, cf, identity)
    if not requirement:
        cf.CFRelease(url)
        return False
    code = ctypes.c_void_p()
    try:
        if security.SecStaticCodeCreateWithPath(url, 0, ctypes.byref(code)) != 0:
            return False
        return security.SecStaticCodeCheckValidity(code, 0, requirement) == 0
    finally:
        for ref in (code, requirement, url):
            if ref:
                cf.CFRelease(ref)


def _create_requirement(security, cf, identity: HelperIdentity) -> ctypes.c_void_p | None:
    requirement_text = (
        f'identifier "{identity.bundle_identifier}" and anchor apple generic '
        f'and certificate leaf[subject.OU] = "{identity.team_identifier}"'
    )
    requirement_text_ref = cf.CFStringCreateWithCString(None, requirement_text.encode("ascii"), 0x08000100)
    if not requirement_text_ref:
        return None
    ref = ctypes.c_void_p()
    try:
        if security.SecRequirementCreateWithString(requirement_text_ref, 0, ctypes.byref(ref)) != 0:
            return None
        return ref
    finally:
        cf.CFRelease(requirement_text_ref)


def root_protected_deployment_path(path: Path) -> bool:
    """Require a root-owned, ACL-free path chain to prevent unprivileged replacement."""
    try:
        current = path
        while True:
            metadata = current.lstat()
            if not _is_trusted_path_entry(metadata) or _has_extended_acl(current):
                return False
            if current.parent == current:
                return True
            current = current.parent
    except OSError:
        return False


def _is_trusted_path_entry(metadata: os.stat_result) -> bool:
    return (
        not stat.S_ISLNK(metadata.st_mode)
        and metadata.st_uid == 0
        and not metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
    )


def _has_extended_acl(path: Path) -> bool:
    """Fail closed on any ACL or inability to inspect one on the deployment path."""
    system_library = find_library("System")
    if system_library is None:
        return True
    system = ctypes.CDLL(system_library, use_errno=True)
    system.acl_get_file.argtypes = [ctypes.c_char_p, ctypes.c_int]
    system.acl_get_file.restype = ctypes.c_void_p
    system.acl_free.argtypes = [ctypes.c_void_p]
    ctypes.set_errno(0)
    acl = system.acl_get_file(os.fsencode(path), 0x00000100)  # ACL_TYPE_EXTENDED
    if acl:
        system.acl_free(acl)
        return True
    return ctypes.get_errno() != errno.ENOENT

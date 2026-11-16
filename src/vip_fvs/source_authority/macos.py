"""Fail-closed adapter to the separately deployed macOS authority helper."""
from __future__ import annotations

from dataclasses import dataclass
import base64
import ctypes
from ctypes.util import find_library
import errno
from enum import Enum
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Callable

from .signature_check import SignatureVerifier


MAX_MESSAGE_BYTES = 65_536
MAX_PUBLIC_KEY_BYTES = 65
MAX_SIGNATURE_BYTES = 72
MAX_RESPONSE_BYTES = 4_096
_ALGORITHM = "ECDSA_P256_SHA256"


class NativeErrorCode(str, Enum):
    HELPER_UNAVAILABLE = "HELPER_UNAVAILABLE"
    HELPER_IDENTITY_UNCONFIGURED = "HELPER_IDENTITY_UNCONFIGURED"
    HELPER_IDENTITY_INVALID = "HELPER_IDENTITY_INVALID"
    UNSUPPORTED_HOST = "UNSUPPORTED_HOST"
    UNSUPPORTED_SECURE_ENCLAVE = "UNSUPPORTED_SECURE_ENCLAVE"
    MISSING_KEY = "MISSING_KEY"
    CANCELLED = "CANCELLED"
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    NATIVE_FAILURE = "NATIVE_FAILURE"
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"
    UNSUPPORTED_ENCODING_OR_ALGORITHM = "UNSUPPORTED_ENCODING_OR_ALGORITHM"
    INVALID_PUBLIC_KEY = "INVALID_PUBLIC_KEY"
    INVALID_SIGNATURE_ENCODING = "INVALID_SIGNATURE_ENCODING"
    KEYCHAIN_FAILURE = "KEYCHAIN_FAILURE"
    INTERACTION_REQUIRED = "INTERACTION_REQUIRED"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"


class NativeAuthorityError(RuntimeError):
    def __init__(self, code: NativeErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code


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
class EnrolledPublicKey:
    key_reference: str
    public_key: bytes
    fingerprint: str


def _check_code_identity(path: Path, identity: HelperIdentity) -> bool:
    """Validate Developer ID signature through Security.framework, without shelling out."""
    if sys.platform != "darwin":
        return False
    import ctypes
    from ctypes.util import find_library

    security_path = find_library("Security")
    core_foundation_path = find_library("CoreFoundation")
    if not security_path or not core_foundation_path:
        return False
    security = ctypes.CDLL(security_path)
    cf = ctypes.CDLL(core_foundation_path)
    c_void_p = ctypes.c_void_p
    c_int32 = ctypes.c_int32
    c_uint32 = ctypes.c_uint32
    c_bool = ctypes.c_bool
    cf.CFStringCreateWithCString.argtypes = [c_void_p, ctypes.c_char_p, c_uint32]
    cf.CFStringCreateWithCString.restype = c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [c_void_p, ctypes.c_char_p, ctypes.c_long, c_bool]
    cf.CFURLCreateFromFileSystemRepresentation.restype = c_void_p
    cf.CFRelease.argtypes = [c_void_p]
    security.SecStaticCodeCreateWithPath.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecStaticCodeCreateWithPath.restype = c_int32
    security.SecRequirementCreateWithString.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecRequirementCreateWithString.restype = c_int32
    security.SecStaticCodeCheckValidity.argtypes = [c_void_p, c_uint32, c_void_p]
    security.SecStaticCodeCheckValidity.restype = c_int32

    url = cf.CFURLCreateFromFileSystemRepresentation(None, os.fsencode(path), len(os.fsencode(path)), False)
    if not url:
        return False
    requirement_text = (
        f'identifier "{identity.bundle_identifier}" and anchor apple generic '
        f'and certificate leaf[subject.OU] = "{identity.team_identifier}"'
    )
    requirement_string = cf.CFStringCreateWithCString(None, requirement_text.encode("ascii"), 0x08000100)
    if not requirement_string:
        cf.CFRelease(url)
        return False
    code = c_void_p()
    requirement = c_void_p()
    try:
        if security.SecStaticCodeCreateWithPath(url, 0, ctypes.byref(code)) != 0:
            return False
        if security.SecRequirementCreateWithString(requirement_string, 0, ctypes.byref(requirement)) != 0:
            return False
        return security.SecStaticCodeCheckValidity(code, 0, requirement) == 0
    finally:
        for ref in (requirement, code, requirement_string, url):
            if ref:
                cf.CFRelease(ref)


class MacOSSignatureVerifier:
    """P-256 verifier whose helper must satisfy a pinned Developer ID requirement."""

    def __init__(
        self,
        executable: str | os.PathLike[str] | None,
        *,
        identity: HelperIdentity | None,
        runner: Callable = subprocess.run,
        identity_checker: Callable[[Path, HelperIdentity], bool] = _check_code_identity,
        deployment_path_checker: Callable[[Path], bool] | None = None,
        platform: str | None = None,
    ) -> None:
        self.executable = Path(executable).expanduser().absolute() if executable is not None else None
        self.identity = identity
        self.runner = runner
        self.identity_checker = identity_checker
        self.deployment_path_checker = deployment_path_checker or _root_protected_deployment_path
        self.platform = sys.platform if platform is None else platform

    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        if (
            not isinstance(public_key, bytes)
            or len(public_key) != MAX_PUBLIC_KEY_BYTES
            or public_key[0] != 0x04
            or not isinstance(message, bytes)
            or not message
            or len(message) > MAX_MESSAGE_BYTES
            or not isinstance(signature, bytes)
            or not 8 <= len(signature) <= MAX_SIGNATURE_BYTES
        ):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native verification input is malformed or too large")
        response = self._call(
            "verify",
            {
                "algorithm": _ALGORITHM,
                "message": _b64(message),
                "public_key": _b64(public_key),
                "public_key_encoding": "X963",
                "signature": _b64(signature),
                "signature_encoding": "X962_DER",
            },
            {"version", "ok", "valid"},
        )
        if type(response["valid"]) is not bool:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response values are invalid")
        return response["valid"]

    def capabilities(self) -> dict[str, object]:
        response = self._call("capabilities", {}, {"version", "ok", "macos_supported", "secure_enclave_host_candidate", "user_presence_capability", "secure_enclave_signing"})
        if any(type(response[name]) is not bool for name in ("macos_supported", "secure_enclave_host_candidate", "user_presence_capability")) or response["secure_enclave_signing"] != "NOT_OBSERVED":
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native capability response is invalid")
        return response

    def public_key(self, key_reference: str) -> bytes:
        response = self._call("public-key", {"key_ref": _key_reference(key_reference)}, {"version", "ok", "algorithm", "key_ref", "public_key_encoding", "public_key", "fingerprint"})
        public_key = _decode_b64(response["public_key"], MAX_PUBLIC_KEY_BYTES)
        from .contracts import fingerprint_public_key

        if (
            response["algorithm"] != _ALGORITHM
            or response["public_key_encoding"] != "X963"
            or response["key_ref"] != key_reference
            or len(public_key) != MAX_PUBLIC_KEY_BYTES
            or public_key[0] != 0x04
            or response["fingerprint"] != fingerprint_public_key(public_key)
        ):
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native public-key response is inconsistent")
        return public_key

    def sign(self, message: bytes, displayed_grant_summary: dict[str, str], key_reference: str) -> bytes:
        if not isinstance(message, bytes) or not message or len(message) > MAX_MESSAGE_BYTES:
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing message is malformed or too large")
        if not isinstance(displayed_grant_summary, dict) or set(displayed_grant_summary) != {"grant_id", "purpose", "scope_summary"}:
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing scope confirmation is incomplete")
        if any(not isinstance(value, str) for value in displayed_grant_summary.values()):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing scope confirmation is malformed")
        response = self._call(
            "sign",
            {"key_ref": _key_reference(key_reference), "message": _b64(message), **displayed_grant_summary},
            {"version", "ok", "signature_encoding", "signature"},
        )
        signature = _decode_b64(response["signature"], MAX_SIGNATURE_BYTES)
        if response["signature_encoding"] != "X962_DER" or not 8 <= len(signature) <= MAX_SIGNATURE_BYTES:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native signature response encoding is invalid")
        return signature

    def enroll(self) -> EnrolledPublicKey:
        response = self._call("enroll", {}, {"version", "ok", "key_ref", "algorithm", "public_key_encoding", "public_key", "fingerprint"})
        key_reference = _key_reference(response["key_ref"])
        public_key = _decode_b64(response["public_key"], MAX_PUBLIC_KEY_BYTES)
        from .contracts import fingerprint_public_key

        if (
            response["algorithm"] != _ALGORITHM
            or response["public_key_encoding"] != "X963"
            or len(public_key) != MAX_PUBLIC_KEY_BYTES
            or public_key[0] != 0x04
            or response["fingerprint"] != fingerprint_public_key(public_key)
        ):
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native enrollment response is inconsistent")
        return EnrolledPublicKey(key_reference, public_key, response["fingerprint"])

    def _call(self, operation: str, fields: dict[str, object], response_fields: set[str]) -> dict[str, object]:
        if self.platform != "darwin":
            raise NativeAuthorityError(NativeErrorCode.UNSUPPORTED_HOST, "macOS Security.framework is unavailable")
        if self.executable is None or not self.executable.is_file() or not os.access(self.executable, os.X_OK):
            raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable")
        if self.identity is None:
            raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_UNCONFIGURED, "native helper identity is not pinned")
        try:
            executable = self.executable.resolve(strict=True)
        except OSError as exc:
            raise NativeAuthorityError(NativeErrorCode.HELPER_UNAVAILABLE, "native helper is unavailable") from exc
        if not self.deployment_path_checker(executable):
            raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper deployment path is writable by an untrusted user")
        if not self.identity_checker(executable, self.identity):
            raise NativeAuthorityError(NativeErrorCode.HELPER_IDENTITY_INVALID, "native helper code identity is invalid")
        request = {"version": 1, "operation": operation, **fields}
        try:
            request_bytes = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        except (TypeError, UnicodeEncodeError) as exc:
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request is malformed") from exc
        if len(request_bytes) > 100_000:
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request exceeded the bound")
        try:
            completed = self.runner(
                [str(executable)],
                input=request_bytes,
                capture_output=True,
                timeout=10.0,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper timed out") from exc
        except OSError as exc:
            raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper could not be started") from exc
        if completed.returncode != 0:
            self._raise_refusal(completed.stdout)
        if not isinstance(completed.stdout, bytes) or len(completed.stdout) > MAX_RESPONSE_BYTES:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response exceeded the bound")
        try:
            response = _load_unique_json(completed.stdout)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid JSON") from exc
        if not isinstance(response, dict):
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response fields are invalid")
        if set(response) != response_fields or type(response.get("version")) is not int or response["version"] != 1 or response.get("ok") is not True:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response values are invalid")
        return response

    @staticmethod
    def _raise_refusal(stdout: bytes) -> None:
        if not isinstance(stdout, bytes) or len(stdout) > MAX_RESPONSE_BYTES:
            raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper refused the operation")
        try:
            response = _load_unique_json(stdout)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper refused the operation") from None
        if (
            not isinstance(response, dict)
            or set(response) != {"version", "ok", "code"}
            or type(response.get("version")) is not int
            or response["version"] != 1
            or response.get("ok") is not False
            or not isinstance(response.get("code"), str)
        ):
            raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper refused the operation")
        try:
            code = NativeErrorCode(response["code"])
        except ValueError:
            code = NativeErrorCode.NATIVE_FAILURE
        raise NativeAuthorityError(code, "native helper refused the operation")


def _b64(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _root_protected_deployment_path(path: Path) -> bool:
    """Require a root-owned, ACL-free path chain to prevent unprivileged replacement."""
    try:
        current = path
        while True:
            metadata = current.lstat()
            if (
                stat.S_ISLNK(metadata.st_mode)
                or metadata.st_uid != 0
                or metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
                or _has_extended_acl(current)
            ):
                return False
            if current.parent == current:
                return True
            current = current.parent
    except OSError:
        return False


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


def _load_unique_json(value: bytes) -> object:
    def object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, item in pairs:
            if key in result:
                raise ValueError("duplicate JSON field")
            result[key] = item
        return result

    return json.loads(value, object_pairs_hook=object_without_duplicates)


def _decode_b64(value: object, maximum: int) -> bytes:
    if not isinstance(value, str):
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64")
    try:
        decoded = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64") from exc
    if len(decoded) > maximum or base64.b64encode(decoded).decode("ascii") != value:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64")
    return decoded


def _key_reference(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"vip\.source-authority\.owner\.[a-z0-9-]{36}", value):
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "invalid source-authority key reference")
    return value

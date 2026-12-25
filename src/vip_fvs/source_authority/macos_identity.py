"""Developer ID validation for the separately deployed native helper."""
from __future__ import annotations

import ctypes
from ctypes.util import find_library
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys


@dataclass(frozen=True)
class HelperIdentity:
    bundle_identifier: str
    team_identifier: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9.-]+", self.bundle_identifier):
            raise ValueError("invalid helper bundle identifier")
        if not re.fullmatch(r"[A-Z0-9]{10}", self.team_identifier):
            raise ValueError("invalid Apple Team ID")


def check_code_identity(path: Path, identity: HelperIdentity) -> bool:
    """Validate Developer ID signature through Security.framework, without shelling out."""
    frameworks = _security_framework()
    return False if frameworks is None else _check_static_code(*frameworks, path, identity)


_CF_STRING_ENCODING_UTF8 = 0x08000100
_CF_NUMBER_SINT64_TYPE = 4

# <Security/CSCommon.h> SecCSFlags
_SEC_CS_CHECK_ALL_ARCHITECTURES = 1 << 0
_SEC_CS_CHECK_NESTED_CODE = 1 << 3
_SEC_CS_STRICT_VALIDATE = 1 << 4
_STRICT_VALIDATION_FLAGS = (
    _SEC_CS_CHECK_ALL_ARCHITECTURES
    | _SEC_CS_CHECK_NESTED_CODE
    | _SEC_CS_STRICT_VALIDATE
)
_SEC_CS_SIGNING_INFORMATION = 1 << 1

# <Security/CSCommon.h> SecCodeSignatureFlags
_SEC_CODE_SIGNATURE_LIBRARY_VALIDATION = 0x2000
_SEC_CODE_SIGNATURE_RUNTIME = 0x10000
_REQUIRED_SIGNATURE_FLAGS = (
    _SEC_CODE_SIGNATURE_RUNTIME | _SEC_CODE_SIGNATURE_LIBRARY_VALIDATION
)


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
    cf.CFDictionaryGetValue.argtypes = [c_void_p, c_void_p]
    cf.CFDictionaryGetValue.restype = c_void_p
    cf.CFNumberGetValue.argtypes = [c_void_p, ctypes.c_long, c_void_p]
    cf.CFNumberGetValue.restype = ctypes.c_bool
    cf.CFRelease.argtypes = [c_void_p]
    security.SecStaticCodeCreateWithPath.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecStaticCodeCreateWithPath.restype = c_int32
    security.SecRequirementCreateWithString.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecRequirementCreateWithString.restype = c_int32
    security.SecStaticCodeCheckValidity.argtypes = [c_void_p, c_uint32, c_void_p]
    security.SecStaticCodeCheckValidity.restype = c_int32
    security.SecCodeCopySigningInformation.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecCodeCopySigningInformation.restype = c_int32
    return security, cf


def _requirement_string(identity: HelperIdentity) -> str:
    return (
        f'identifier "{identity.bundle_identifier}" and anchor apple generic '
        f'and certificate 1[field.1.2.840.113635.100.6.2.6] '
        f'and certificate leaf[field.1.2.840.113635.100.6.1.13] '
        f'and certificate leaf[subject.OU] = "{identity.team_identifier}"'
    )


def _check_static_code(security, cf, path: Path, identity: HelperIdentity) -> bool:
    encoded_path = os.fsencode(path)
    url = cf.CFURLCreateFromFileSystemRepresentation(None, encoded_path, len(encoded_path), False)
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
        if security.SecStaticCodeCheckValidity(code, _STRICT_VALIDATION_FLAGS, requirement) != 0:
            return False
        return _has_hardened_runtime_flags(security, cf, code)
    finally:
        for ref in (code, requirement, url):
            if ref:
                cf.CFRelease(ref)


def _has_hardened_runtime_flags(security, cf, code: ctypes.c_void_p) -> bool:
    info = ctypes.c_void_p()
    if security.SecCodeCopySigningInformation(code, _SEC_CS_SIGNING_INFORMATION, ctypes.byref(info)) != 0 or not info:
        return False
    key_ref = cf.CFStringCreateWithCString(None, b"flags", _CF_STRING_ENCODING_UTF8)
    try:
        if not key_ref:
            return False
        flags_ref = cf.CFDictionaryGetValue(info, key_ref)
        if not flags_ref:
            return False
        flags = ctypes.c_int64(0)
        if not cf.CFNumberGetValue(flags_ref, _CF_NUMBER_SINT64_TYPE, ctypes.byref(flags)):
            return False
        return (flags.value & _REQUIRED_SIGNATURE_FLAGS) == _REQUIRED_SIGNATURE_FLAGS
    finally:
        if key_ref:
            cf.CFRelease(key_ref)
        cf.CFRelease(info)


def _create_requirement(security, cf, identity: HelperIdentity) -> ctypes.c_void_p | None:
    requirement_text = _requirement_string(identity)
    requirement_text_ref = cf.CFStringCreateWithCString(None, requirement_text.encode("ascii"), _CF_STRING_ENCODING_UTF8)
    if not requirement_text_ref:
        return None
    ref = ctypes.c_void_p()
    try:
        if security.SecRequirementCreateWithString(requirement_text_ref, 0, ctypes.byref(ref)) != 0:
            return None
        return ref
    finally:
        cf.CFRelease(requirement_text_ref)

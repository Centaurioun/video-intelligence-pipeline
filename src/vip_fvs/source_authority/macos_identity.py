"""Developer ID validation for the separately deployed native helper."""
from __future__ import annotations

import ctypes
from ctypes.util import find_library
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys


K_CF_STRING_ENCODING_UTF8 = 0x08000100
K_CF_NUMBER_SINT64_TYPE = 4

# Security.framework SecCSFlags (CSCommon.h / SecStaticCode.h)
# SecStaticCodeCheckValidity with K_SEC_CS_CHECK_ALL_ARCHITECTURES validates
# the signature, nested code, and Developer ID requirement across all slices of
# a universal binary. SecCodeCopySigningInformation below inspects kSecCodeInfoFlags
# ("flags") for the static code's default/host architecture slice only.
K_SEC_CS_CHECK_ALL_ARCHITECTURES = 1 << 0
K_SEC_CS_CHECK_NESTED_CODE = 1 << 3
K_SEC_CS_STRICT_VALIDATE = 1 << 4
STRICT_VALIDATION_FLAGS = (
    K_SEC_CS_CHECK_ALL_ARCHITECTURES
    | K_SEC_CS_CHECK_NESTED_CODE
    | K_SEC_CS_STRICT_VALIDATE
)
K_SEC_CS_SIGNING_INFORMATION = 1 << 1

# Security.framework SecCodeSignatureFlags (CSCommon.h)
K_SEC_CODE_SIGNATURE_LIBRARY_VALIDATION = 0x00002000
K_SEC_CODE_SIGNATURE_RUNTIME = 0x00010000
REQUIRED_CODE_SIGNING_FLAGS = (
    K_SEC_CODE_SIGNATURE_RUNTIME | K_SEC_CODE_SIGNATURE_LIBRARY_VALIDATION
)

# Apple Developer ID Application certificate OIDs
DEVELOPER_ID_CA_OID = "1.2.840.113635.100.6.2.6"
DEVELOPER_ID_APPLICATION_OID = "1.2.840.113635.100.6.1.13"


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


def _security_framework():
    if sys.platform != "darwin":
        return None
    security_path = find_library("Security")
    core_foundation_path = find_library("CoreFoundation")
    if not security_path or not core_foundation_path:
        return None
    try:
        security = ctypes.CDLL(security_path)
        cf = ctypes.CDLL(core_foundation_path)
        _configure_framework_bindings(security, cf)
    except (OSError, AttributeError):
        return None
    return security, cf


def _configure_framework_bindings(security, cf) -> None:
    c_void_p, c_int32, c_uint32 = ctypes.c_void_p, ctypes.c_int32, ctypes.c_uint32
    cf.CFStringCreateWithCString.argtypes = [c_void_p, ctypes.c_char_p, c_uint32]
    cf.CFStringCreateWithCString.restype = c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
    cf.CFURLCreateFromFileSystemRepresentation.restype = c_void_p
    cf.CFDictionaryGetValue.argtypes = [c_void_p, c_void_p]
    cf.CFDictionaryGetValue.restype = c_void_p
    cf.CFGetTypeID.argtypes = [c_void_p]
    cf.CFGetTypeID.restype = ctypes.c_ulong
    cf.CFNumberGetTypeID.argtypes = []
    cf.CFNumberGetTypeID.restype = ctypes.c_ulong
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


def _release_cf_refs(cf, *refs) -> None:
    for ref in refs:
        if ref:
            cf.CFRelease(ref)


def _create_static_code(security, url) -> ctypes.c_void_p | None:
    code = ctypes.c_void_p()
    status = security.SecStaticCodeCreateWithPath(url, 0, ctypes.byref(code))
    return code if status == 0 and code else None


def _check_static_code(security, cf, path: Path, identity: HelperIdentity) -> bool:
    raw_path = os.fsencode(path)
    url = cf.CFURLCreateFromFileSystemRepresentation(None, raw_path, len(raw_path), False)
    if not url:
        return False
    requirement = _create_requirement(security, cf, identity)
    if not requirement:
        cf.CFRelease(url)
        return False
    code = _create_static_code(security, url)
    try:
        if not code:
            return False
        if security.SecStaticCodeCheckValidity(code, STRICT_VALIDATION_FLAGS, requirement) != 0:
            return False
        return _has_required_signing_flags(security, cf, code)
    finally:
        _release_cf_refs(cf, code, requirement, url)


def _copy_signing_info(security, code: ctypes.c_void_p) -> ctypes.c_void_p | None:
    info = ctypes.c_void_p()
    status = security.SecCodeCopySigningInformation(code, K_SEC_CS_SIGNING_INFORMATION, ctypes.byref(info))
    return info if status == 0 and info else None


def _read_signing_flags(cf, info: ctypes.c_void_p) -> int | None:
    flags_key = cf.CFStringCreateWithCString(None, b"flags", K_CF_STRING_ENCODING_UTF8)
    if not flags_key:
        return None
    try:
        flags_ref = cf.CFDictionaryGetValue(info, flags_key)
        if not flags_ref or cf.CFGetTypeID(flags_ref) != cf.CFNumberGetTypeID():
            return None
        flags_value = ctypes.c_int64()
        if not cf.CFNumberGetValue(flags_ref, K_CF_NUMBER_SINT64_TYPE, ctypes.byref(flags_value)):
            return None
        return flags_value.value if flags_value.value >= 0 else None
    finally:
        cf.CFRelease(flags_key)


def _has_required_signing_flags(security, cf, code: ctypes.c_void_p) -> bool:
    info = _copy_signing_info(security, code)
    if not info:
        return False
    try:
        flags = _read_signing_flags(cf, info)
        return flags is not None and (flags & REQUIRED_CODE_SIGNING_FLAGS) == REQUIRED_CODE_SIGNING_FLAGS
    finally:
        cf.CFRelease(info)


def _build_requirement_text(identity: HelperIdentity) -> str:
    return (
        f'identifier "{identity.bundle_identifier}" '
        f"and anchor apple generic "
        f"and certificate 1[field.{DEVELOPER_ID_CA_OID}] "
        f"and certificate leaf[field.{DEVELOPER_ID_APPLICATION_OID}] "
        f'and certificate leaf[subject.OU] = "{identity.team_identifier}"'
    )


def _create_requirement(security, cf, identity: HelperIdentity) -> ctypes.c_void_p | None:
    requirement_text = _build_requirement_text(identity)
    requirement_text_ref = cf.CFStringCreateWithCString(None, requirement_text.encode("ascii"), K_CF_STRING_ENCODING_UTF8)
    if not requirement_text_ref:
        return None
    ref = ctypes.c_void_p()
    try:
        if security.SecRequirementCreateWithString(requirement_text_ref, 0, ctypes.byref(ref)) != 0 or not ref:
            return None
        return ref
    finally:
        cf.CFRelease(requirement_text_ref)

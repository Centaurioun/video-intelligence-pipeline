"""Developer ID validation for the separately deployed native helper."""
from __future__ import annotations

import ctypes
from ctypes.util import find_library
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re
import sys
from types import MappingProxyType
from typing import Mapping


# Values are the documented uint32_t Security.framework SecCSFlags from SecCode.h.
_SEC_CS_SIGNING_INFORMATION = 1 << 1
_SEC_CS_REQUIREMENT_INFORMATION = 1 << 2


@dataclass(frozen=True)
class HelperIdentity:
    bundle_identifier: str
    team_identifier: str
    signer_profile: str | None = None
    leaf_certificate_sha256: str | None = None
    executable_sha256: str | None = None
    entitlements: Mapping[str, object] = field(default_factory=lambda: MappingProxyType({}))
    code_signing_options: tuple[str, ...] = ()
    path: str | None = None

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9.-]+", self.bundle_identifier):
            raise ValueError("invalid helper bundle identifier")
        if not re.fullmatch(r"[A-Z0-9]{10}", self.team_identifier):
            raise ValueError("invalid Apple Team ID")
        if self.signer_profile is not None and self.signer_profile != "APPLE_DEVELOPMENT_LOCAL_V1":
            raise ValueError("unsupported helper signer profile")
        for label, value in (("leaf certificate", self.leaf_certificate_sha256),
                             ("executable", self.executable_sha256)):
            if value is not None and not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError(f"invalid helper {label} SHA-256")
        if type(self.entitlements) not in (dict, MappingProxyType):
            raise ValueError("helper entitlements must be a closed mapping")
        object.__setattr__(self, "entitlements", MappingProxyType(dict(self.entitlements)))
        if type(self.code_signing_options) is not tuple:
            raise ValueError("helper code-signing options must be immutable")
        if self.signer_profile is not None and (
            self.leaf_certificate_sha256 is None or self.executable_sha256 is None
            or dict(self.entitlements) != {} or self.code_signing_options != ("CS_REQUIRE_LV", "CS_RUNTIME")
            or self.path is None
        ):
            raise ValueError("pinned Apple Development helper identity is incomplete")
        if self.signer_profile is None and (
            self.leaf_certificate_sha256 is not None or self.executable_sha256 is not None
            or self.code_signing_options or self.path is not None or self.entitlements
        ):
            raise ValueError("legacy helper identity cannot carry partial deployment pins")


def check_code_identity(path: Path, identity: HelperIdentity) -> bool:
    """Validate Developer ID signature through Security.framework, without shelling out."""
    frameworks = _security_framework()
    if frameworks is None:
        return False
    if identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1":
        return _check_apple_development_code(*frameworks, path, identity)
    return _check_static_code(*frameworks, path, identity)


def validate_apple_development_facts(
    identity: HelperIdentity, *, executable_sha256: str, leaf_certificate_sha256: str,
    bundle_identifier: str, team_identifier: str, entitlements: Mapping[str, object], code_flags: int,
) -> bool:
    """Pure comparison for Security.framework observations; suitable for synthetic tests."""
    required = 0x00002000 | 0x00010000  # CS_REQUIRE_LV | CS_RUNTIME
    return bool(
        identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1"
        and executable_sha256 == identity.executable_sha256
        and leaf_certificate_sha256 == identity.leaf_certificate_sha256
        and bundle_identifier == identity.bundle_identifier
        and team_identifier == identity.team_identifier
        and type(entitlements) in (dict, MappingProxyType) and not entitlements
        and type(code_flags) is int and code_flags & required == required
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
    cf.CFRelease.argtypes = [c_void_p]
    security.SecStaticCodeCreateWithPath.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecStaticCodeCreateWithPath.restype = c_int32
    security.SecRequirementCreateWithString.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecRequirementCreateWithString.restype = c_int32
    security.SecStaticCodeCheckValidity.argtypes = [c_void_p, c_uint32, c_void_p]
    security.SecStaticCodeCheckValidity.restype = c_int32
    security.SecCodeCopySigningInformation.argtypes = [c_void_p, c_uint32, ctypes.POINTER(c_void_p)]
    security.SecCodeCopySigningInformation.restype = c_int32
    security.SecCertificateCopyData.argtypes = [c_void_p]
    security.SecCertificateCopyData.restype = c_void_p
    cf.CFDictionaryGetValue.argtypes = [c_void_p, c_void_p]
    cf.CFDictionaryGetValue.restype = c_void_p
    cf.CFGetTypeID.argtypes = [c_void_p]
    cf.CFGetTypeID.restype = ctypes.c_ulong
    cf.CFDictionaryGetTypeID.restype = ctypes.c_ulong
    cf.CFDataGetTypeID.restype = ctypes.c_ulong
    cf.CFDictionaryGetCount.argtypes = [c_void_p]
    cf.CFDictionaryGetCount.restype = ctypes.c_long
    cf.CFArrayGetCount.argtypes = [c_void_p]
    cf.CFArrayGetCount.restype = ctypes.c_long
    cf.CFArrayGetValueAtIndex.argtypes = [c_void_p, ctypes.c_long]
    cf.CFArrayGetValueAtIndex.restype = c_void_p
    cf.CFDataGetLength.argtypes = [c_void_p]
    cf.CFDataGetLength.restype = ctypes.c_long
    cf.CFDataGetBytePtr.argtypes = [c_void_p]
    cf.CFDataGetBytePtr.restype = ctypes.POINTER(ctypes.c_ubyte)
    cf.CFNumberGetValue.argtypes = [c_void_p, ctypes.c_int, c_void_p]
    cf.CFNumberGetValue.restype = ctypes.c_bool
    cf.CFStringGetCString.argtypes = [c_void_p, ctypes.c_char_p, ctypes.c_long, c_uint32]
    cf.CFStringGetCString.restype = ctypes.c_bool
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
    if identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1":
        # Apple TN3127 requires both the Apple Development leaf CN and WWDR issuer OID.
        requirement_text += (
            ' and certificate leaf[subject.CN] = "Apple Development: "*'
            ' and certificate 1[field.1.2.840.113635.100.6.2.1] exists'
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


def _check_apple_development_code(security, cf, path: Path, identity: HelperIdentity) -> bool:
    executable_digest = _sha256_file(path)
    if executable_digest is None:
        return False
    if executable_digest != identity.executable_sha256:
        return False
    url = cf.CFURLCreateFromFileSystemRepresentation(None, os.fsencode(path), len(os.fsencode(path)), False)
    requirement = _create_requirement(security, cf, identity)
    if not url or not requirement:
        if url:
            cf.CFRelease(url)
        if requirement:
            cf.CFRelease(requirement)
        return False
    code, information, certificate_data = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    try:
        if security.SecStaticCodeCreateWithPath(url, 0, ctypes.byref(code)) != 0:
            return False
        if security.SecStaticCodeCheckValidity(code, 0x80000000, requirement) != 0:  # kSecCSConsiderExpiration
            return False
        if _copy_signing_information(security, code, ctypes.byref(information)) != 0 or not information:
            return False
        certs = _signing_value(security, cf, information, "kSecCodeInfoCertificates")
        if not certs or cf.CFArrayGetCount(certs) < 1:
            return False
        leaf = cf.CFArrayGetValueAtIndex(certs, 0)
        certificate_data = security.SecCertificateCopyData(leaf)
        if not certificate_data:
            return False
        leaf_digest = hashlib.sha256(_cf_data_bytes(cf, certificate_data)).hexdigest()
        identifier = _cf_string(cf, _signing_value(security, cf, information, "kSecCodeInfoIdentifier"))
        team = _cf_string(cf, _signing_value(security, cf, information, "kSecCodeInfoTeamIdentifier"))
        entitlements = _native_entitlements(security, cf, information)
        flags_value = _signing_value(security, cf, information, "kSecCodeInfoFlags")
        flags = ctypes.c_longlong()
        if not flags_value or not cf.CFNumberGetValue(flags_value, 4, ctypes.byref(flags)):
            return False
        return validate_apple_development_facts(
            identity, executable_sha256=executable_digest, leaf_certificate_sha256=leaf_digest,
            bundle_identifier=identifier, team_identifier=team, entitlements=entitlements, code_flags=flags.value,
        )
    except (OSError, ValueError, TypeError):
        return False
    finally:
        for ref in (certificate_data, information, code, requirement, url):
            if ref:
                cf.CFRelease(ref)


def _copy_signing_information(security, code, output) -> int:
    """Request both documented signing and embedded requirement information."""
    flags = _SEC_CS_SIGNING_INFORMATION | _SEC_CS_REQUIREMENT_INFORMATION
    return security.SecCodeCopySigningInformation(code, flags, output)


def _native_entitlements(security, cf, information) -> Mapping[str, object]:
    """Interpret Security.framework entitlement observations without guessing empty."""
    entitlement_dict = _signing_value(security, cf, information, "kSecCodeInfoEntitlementsDict")
    entitlement_blob = _signing_value(security, cf, information, "kSecCodeInfoEntitlements")
    if entitlement_dict:
        if cf.CFGetTypeID(entitlement_dict) != cf.CFDictionaryGetTypeID():
            raise ValueError("entitlement dictionary has an unexpected native type")
        count = cf.CFDictionaryGetCount(entitlement_dict)
        return _interpret_entitlement_observation(
            dictionary_present=True,
            dictionary_count=count,
            blob_present=_validated_entitlement_blob(cf, entitlement_blob),
        )
    return _interpret_entitlement_observation(
        dictionary_present=False,
        dictionary_count=None,
        blob_present=_validated_entitlement_blob(cf, entitlement_blob),
    )


def _validated_entitlement_blob(cf, value) -> bool:
    if not value:
        return False
    if cf.CFGetTypeID(value) != cf.CFDataGetTypeID():
        raise ValueError("entitlement blob has an unexpected native type")
    return True


def _interpret_entitlement_observation(
    *, dictionary_present: bool, dictionary_count: int | None, blob_present: bool,
) -> Mapping[str, object]:
    """Map successful native observations to the approved empty-entitlements policy."""
    if type(dictionary_present) is not bool or type(blob_present) is not bool:
        raise ValueError("entitlement observation flags are malformed")
    if not dictionary_present:
        if dictionary_count is not None:
            raise ValueError("missing entitlement dictionary has a contradictory count")
        if blob_present:
            raise ValueError("nonstandard entitlement blob cannot establish the approved policy")
        return {}
    if type(dictionary_count) is not int or dictionary_count < 0 or not blob_present:
        raise ValueError("entitlement dictionary observation is incomplete")
    if dictionary_count == 0:
        return {}
    return {"<present>": True}
def _signing_value(security, cf, information, symbol: str):
    key = ctypes.c_void_p.in_dll(security, symbol).value
    return None if not key else cf.CFDictionaryGetValue(information, key)


def _cf_data_bytes(cf, data) -> bytes:
    length = cf.CFDataGetLength(data)
    pointer = cf.CFDataGetBytePtr(data)
    if length <= 0 or not pointer:
        raise ValueError("empty certificate data")
    return ctypes.string_at(pointer, length)


def _cf_string(cf, value) -> str:
    if not value:
        raise ValueError("missing signing identity string")
    buffer = ctypes.create_string_buffer(1024)
    if not cf.CFStringGetCString(value, buffer, len(buffer), 0x08000100):
        raise ValueError("invalid signing identity string")
    return buffer.value.decode("utf-8", "strict")


def _sha256_file(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None

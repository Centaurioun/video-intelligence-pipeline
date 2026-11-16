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

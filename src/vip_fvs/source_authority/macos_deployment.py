"""Root-owned, ACL-free deployment path checks for the native helper."""
from __future__ import annotations

import ctypes
from ctypes.util import find_library
import errno
import os
from pathlib import Path
import stat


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

"""Load private folder grants."""
import json
import os
import re


def settings(path):
    try:
        info = path.lstat()
        if path.is_symlink():
            return {}
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            return {}
        value = json.loads(path.read_text())
        return value if isinstance(value, dict) else {}
    except (ValueError, OSError):
        return {}


def folder_rules(path):
    folders = settings(path).get("folders", {})
    if not isinstance(folders, dict):
        return {}
    valid = all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", alias) and isinstance(rule, dict)
                for alias, rule in folders.items())
    return folders if valid else {}


def _flag_enabled(raw, key, grant_enabled):
    return grant_enabled and raw.get(key) is True


def session_capabilities(path):
    """Return explicit trusted local session capability flags intersected with grants."""
    data = settings(path)
    raw = data.get("session_capabilities")
    if type(raw) is not dict:
        return (False, False, False)
    return (
        _flag_enabled(raw, "allow_library_management", bool(folder_rules(path))),
        _flag_enabled(raw, "allow_collection_read", data.get("collection_read") is True),
        _flag_enabled(raw, "allow_collection_write", data.get("collection_write") is True),
    )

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

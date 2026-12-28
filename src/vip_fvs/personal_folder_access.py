"""Validate private management settings and pinned library roots."""
from contextlib import closing
import json
import os
from pathlib import Path
import re

def error(code):
    return {"status": "ERROR", "error_code": code}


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


def _check_location(path, state, allowed):
    if allowed is not None and path != allowed:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    if path.is_relative_to(state) or state.is_relative_to(path):
        raise ValueError("LIBRARY_SCOPE_DENIED")


def pinned_folder(rule, state, allowed):
    path = Path(rule["path"])
    _check_location(path, state, allowed)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    if not path.is_dir():
        raise ValueError("LIBRARY_OFFLINE")
    info = path.lstat()
    if (info.st_dev, info.st_ino) != (rule["device"], rule["inode"]):
        raise ValueError("LIBRARY_OFFLINE")
    return path


def folder_rules(path):
    folders = settings(path).get("folders", {})
    if not isinstance(folders, dict):
        return {}
    valid = all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", alias) and isinstance(rule, dict)
                for alias, rule in folders.items())
    return folders if valid else {}


def discover_registered(state, config, allowed):
    """Private launcher opt-in. Never expand a running MCP session."""
    from .personal_library_registry import PersonalLibraryRegistry

    roots = {_discovery_root(rule, state, allowed) for rule in folder_rules(config).values()}
    roots.discard(None)
    if not roots:
        return set()
    with closing(PersonalLibraryRegistry(state / "registry")) as db:
        return {item.library_id for item in db.libraries() if Path(item.root_path) in roots}


def _discovery_root(rule, state, allowed):
    if rule.get("discover") is not True:
        return None
    try:
        return pinned_folder(rule, state, allowed)
    except (KeyError, ValueError, OSError, TypeError):
        return None

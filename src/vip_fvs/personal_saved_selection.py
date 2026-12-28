"""Private, immutable CLI replay arguments for reviewed personal searches."""
import json
import os
import re
import tempfile


def _selection_path(root, name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise ValueError("INVALID_SELECTION_NAME")
    directory = root / "selections"
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if directory.is_symlink():
        raise ValueError("PRIVATE_SELECTIONS_REQUIRED")
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("PRIVATE_SELECTIONS_REQUIRED")
    return directory / (name + ".json")


def load_selection(root, name):
    path = _selection_path(root, name)
    if path.is_symlink() or path.stat().st_size > 65536:
        raise ValueError("INVALID_SELECTION")
    return _validate_selection(json.loads(path.read_text()))


def _validate_selection(args):
    if not isinstance(args, dict) or not args.get("reviewed_refs"):
        raise ValueError("INVALID_SELECTION")
    if set(args) - {"english_query", "library_ids", "seconds", "alternatives", "reviewed_refs"}:
        raise ValueError("INVALID_SELECTION")
    return args


def save_selection(root, name, args):
    path = _selection_path(root, name)
    if not args.get("reviewed_refs") or "similar_to" in args:
        raise ValueError("REVIEWED_SELECTION_REQUIRED")
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent) as temp:
        json.dump(args, temp)
        temp.flush()
        os.fsync(temp.fileno())
        try:
            os.link(temp.name, path)
        except FileExistsError:
            if load_selection(root, name) != args:
                raise

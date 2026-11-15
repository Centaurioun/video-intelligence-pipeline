from __future__ import annotations

import builtins
import glob
import os
from pathlib import Path

import pytest


def _is_selected_source(path, roots):
    value = os.fsdecode(os.fspath(path))
    return any(value == root or value.startswith(root.rstrip("/") + "/") for root in roots)


def _guard_path_operation(monkeypatch, target, name, roots):
    original = getattr(target, name)

    def guarded(path, *args, **kwargs):
        if _is_selected_source(path, roots):
            raise AssertionError(f"source {name} forbidden for {path}")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(target, name, guarded)


@pytest.fixture
def guard_selected_source_io():
    def install(monkeypatch, sources):
        roots = frozenset(root for root, _ in sources)
        path_type = type(Path("/"))
        path_methods = (
            "stat", "lstat", "exists", "is_file", "is_dir", "is_symlink", "resolve",
            "open", "read_bytes", "glob", "rglob", "iterdir",
        )
        path_methods += ("readlink",) if hasattr(path_type, "readlink") else ()
        for name in path_methods:
            _guard_path_operation(monkeypatch, path_type, name, roots)
        for target, names in (
            (os, ("stat", "lstat", "open", "scandir", "listdir", "walk", "fwalk", "readlink", "access")),
            (builtins, ("open",)),
            (glob, ("glob", "iglob")),
            (os.path, ("realpath", "islink", "lexists")),
        ):
            for name in names:
                if hasattr(target, name):
                    _guard_path_operation(monkeypatch, target, name, roots)

    return install

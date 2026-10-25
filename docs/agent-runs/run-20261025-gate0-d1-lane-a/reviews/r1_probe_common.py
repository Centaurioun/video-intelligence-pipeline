"""R1 independent probe harness (review-only; never imported by the candidate).

Purpose: prove exit-code / evidence-state / file-access ordering claims for the
Gate-0 D-1 authorized_local path using R1's *own* spies, not the implementer's
test doubles.  Run with the candidate worktree as cwd and

    PYTHONPATH=src:experiments:scripts .venv/bin/python r1_probe_*.py
"""
from __future__ import annotations

import builtins
import contextlib
import io
import json
import os
import pathlib
import sys
import traceback
from typing import Any, Callable, Iterable

RECORDS: list[tuple[str, str]] = []
ACTIVE = False


def _resolve(path: Any) -> str:
    try:
        return str(pathlib.Path(os.fspath(path)))
    except Exception:  # noqa: BLE001 - int fds and odd types are not paths
        return f"<non-path:{type(path).__name__}>"


def _wrap(kind: str, original: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if ACTIVE:
            target = args[0] if args else kwargs.get("file", kwargs.get("path"))
            RECORDS.append((kind, _resolve(target)))
        return original(*args, **kwargs)

    wrapper.__wrapped__ = original  # type: ignore[attr-defined]
    return wrapper


class Spy:
    """Patch every filesystem accessor R1 relies on; record target paths."""

    _PATCHES = (
        ("builtins.open", builtins, "open"),
        ("io.open", io, "open"),
        ("os.open", os, "open"),
        ("os.stat", os, "stat"),
        ("os.lstat", os, "lstat"),
        ("os.access", os, "access"),
        ("os.scandir", os, "scandir"),
        ("os.listdir", os, "listdir"),
        ("pathlib.Path.open", pathlib.Path, "open"),
        ("pathlib.Path.stat", pathlib.Path, "stat"),
        ("pathlib.Path.lstat", pathlib.Path, "lstat"),
        ("pathlib.Path.exists", pathlib.Path, "exists"),
        ("pathlib.Path.is_file", pathlib.Path, "is_file"),
        ("pathlib.Path.read_text", pathlib.Path, "read_text"),
        ("pathlib.Path.read_bytes", pathlib.Path, "read_bytes"),
    )

    def __enter__(self) -> "Spy":
        global ACTIVE
        RECORDS.clear()
        self._saved: list[tuple[Any, str, Any]] = []
        for kind, owner, name in self._PATCHES:
            if not hasattr(owner, name):
                continue
            original = getattr(owner, name)
            if getattr(original, "__wrapped__", None) is not None:
                continue
            patched = _wrap(kind, original)
            self._saved.append((owner, name, original))
            setattr(owner, name, patched)
        ACTIVE = True
        return self

    def __exit__(self, *exc: Any) -> None:
        global ACTIVE
        ACTIVE = False
        for owner, name, original in reversed(self._saved):
            setattr(owner, name, original)


def calls(kind: str | None = None, suffix: str | None = None) -> list[str]:
    return [path for k, path in RECORDS if (kind is None or k == kind) and (suffix is None or path.endswith(suffix))]


def paths_touching(fragment: str) -> list[str]:
    return [path for _kind, path in RECORDS if fragment in path]


class FunctionSpy:
    """Patch module-level callables in place; record invocation arguments."""

    def __init__(self, module: Any, name: str) -> None:
        self.module = module
        self.name = name
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def __enter__(self) -> "FunctionSpy":
        self.original = getattr(self.module, self.name)
        spy = self

        def wrapper(*args: Any, **kwargs: Any) -> Any:
            spy.calls.append((args, kwargs))
            return spy.original(*args, **kwargs)

        setattr(self.module, self.name, wrapper)
        return self

    def __exit__(self, *exc: Any) -> None:
        setattr(self.module, self.name, self.original)


def run_cli(argv: list[str], cwd: str | None = None) -> tuple[int, str, str]:
    """Invoke gate0.cli.main in-process (needed for monkeypatched spies)."""
    from gate0 import cli

    out, err = io.StringIO(), io.StringIO()
    old_cwd = os.getcwd()
    if cwd:
        os.chdir(cwd)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(argv)
    except SystemExit as exc:  # argparse
        rc = int(exc.code or 0)
    finally:
        os.chdir(old_cwd)
    return int(rc), out.getvalue(), err.getvalue()


def run_python(module: str, func: str, *args: Any, **kwargs: Any) -> tuple[Any, str]:
    """Invoke an arbitrary gate0 callable, capturing stdout; returns (result, stdout)."""
    import importlib

    mod = importlib.import_module(module)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = getattr(mod, func)(*args, **kwargs)
    return result, out.getvalue()


def json_stdout(stdout: str) -> dict:
    text = stdout.strip()
    start = text.find("{")
    if start < 0:
        raise AssertionError(f"no JSON object on stdout: {text[:400]!r}")
    return json.loads(text[start:])


def fail(msg: str) -> None:
    raise AssertionError(msg)


def expect(condition: bool, msg: str) -> None:
    if not condition:
        fail(msg)


if __name__ == "__main__":
    print("r1_probe_common: import-only harness; run r1_probe_negative_*.py")

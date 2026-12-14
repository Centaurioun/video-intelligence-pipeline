#!/usr/bin/env python3
"""Fail-closed, one-shot admission controller for the EX-078 diagnostic.

This controller is a guard only. Its receipt is not authorization to run a
fixture: the parent must first verify EX-078's conditional predicates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Callable, Sequence

MAX_LAUNCHES = 2
MAX_CONCURRENT_CHILDREN = 1
FIXTURE_LIFETIME_S = 18
GENERATION_DEADLINE_S = 30
DIAGNOSTIC_BODY_DEADLINE_S = 60
INVOCATION_DEADLINE_S = 90
MAX_WAIT_S = 5
RETRIES = 0
IDENTITY_KEYS = {"candidate_sha", "candidate_tree", "branch", "worktree", "toolchain_lock", "toolchain_sha256"}


class AdmissionError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(root: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", "-C", str(root), *args], check=True,
                           capture_output=True, text=True, timeout=MAX_WAIT_S)
    except (OSError, subprocess.SubprocessError) as e:
        raise AdmissionError(f"git identity probe failed: {e}") from e
    return p.stdout.strip()


def validate_identity(spec: object) -> dict:
    if not isinstance(spec, dict) or set(spec) != IDENTITY_KEYS:
        raise AdmissionError("identity must contain exactly the required fields")
    for key in IDENTITY_KEYS:
        if not isinstance(spec[key], str) or not spec[key].strip():
            raise AdmissionError(f"identity field missing or malformed: {key}")
    root = Path(spec["worktree"]).resolve(strict=True)
    if not root.is_dir() or Path(_git(root, "rev-parse", "--show-toplevel")).resolve() != root:
        raise AdmissionError("worktree root mismatch")
    observed = {
        "candidate_sha": _git(root, "rev-parse", "HEAD"),
        "candidate_tree": _git(root, "rev-parse", "HEAD^{tree}"),
        "branch": _git(root, "branch", "--show-current"),
    }
    if _git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise AdmissionError("worktree is dirty")
    for k, v in observed.items():
        if spec[k] != v:
            raise AdmissionError(f"candidate identity mismatch: {k}")
    lock = Path(spec["toolchain_lock"])
    if not lock.is_absolute() or lock.is_symlink() or not lock.is_file():
        raise AdmissionError("toolchain lock missing, non-regular, or symlinked")
    if _sha256(lock) != spec["toolchain_sha256"]:
        raise AdmissionError("toolchain lock digest mismatch")
    return {**observed, "worktree": str(root), "toolchain_lock": str(lock),
            "toolchain_sha256": spec["toolchain_sha256"]}


def _atomic_receipt(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive lock prevents duplicate invocation receipts and concurrent writers.
    lock = path.with_suffix(path.suffix + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as e:
        raise AdmissionError("duplicate or concurrent admission receipt") from e
    try:
        if os.path.lexists(path):
            raise AdmissionError("duplicate or stale admission receipt; manual reconciliation required")
        os.write(fd, (json.dumps(payload, sort_keys=True) + "\n").encode())
        os.fsync(fd)
        os.close(fd)
        fd = -1
        tmp_fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, sort_keys=True)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_name, path)
            dfd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
    except OSError as e:
        raise AdmissionError(f"durable receipt write failed: {e}") from e
    finally:
        if fd >= 0:
            os.close(fd)
        try:
            os.unlink(lock)
        except FileNotFoundError:
            pass


def cleanup_is_safe(*, expected_generation: str, observed_generation: str | None,
                    retired: bool) -> bool:
    """Cleanup eligibility: exact known generation and positively retired only."""
    return bool(expected_generation and observed_generation == expected_generation and retired)


def run_admitted(spec: object, receipt: Path, planned_launches: int,
                 command: Sequence[str], *, runner: Callable = subprocess.Popen,
                 clock: Callable[[], float] = time.monotonic) -> int:
    """Reserve all possible launch slots, then run exactly one bounded command."""
    if not isinstance(planned_launches, int) or isinstance(planned_launches, bool) or not 0 <= planned_launches <= MAX_LAUNCHES:
        raise AdmissionError("launch budget outside 0..2")
    if not command or any(not isinstance(x, str) or not x for x in command):
        raise AdmissionError("command missing or malformed")
    identity = validate_identity(spec)
    now = clock()
    record = {"schema": "vip-c03-ex078-admission-v1", "identity": identity,
              "created_monotonic": now, "invocation_deadline_monotonic": now + INVOCATION_DEADLINE_S,
              "diagnostic_body_deadline_s": DIAGNOSTIC_BODY_DEADLINE_S,
              "fixture_lifetime_s": FIXTURE_LIFETIME_S,
              "generation_deadline_s_including_retirement": GENERATION_DEADLINE_S,
              "max_wait_s": MAX_WAIT_S, "max_concurrent_children": MAX_CONCURRENT_CHILDREN,
              "retries": RETRIES, "reserved_launches": [
                  {"slot": n, "state": "RESERVED_BEFORE_INVOKE"} for n in range(planned_launches)]}
    _atomic_receipt(receipt, record)
    deadline = now + INVOCATION_DEADLINE_S
    body_deadline = now + DIAGNOSTIC_BODY_DEADLINE_S
    if clock() >= min(deadline, body_deadline):
        raise AdmissionError("reserved admission expired before invocation; no command started")
    try:
        child = runner(list(command), shell=False, close_fds=True)
    except Exception as e:
        raise AdmissionError(f"invocation start failed after reservation: {e}") from e
    # Poll in <=5s waits; never signal an unknown process or descendant.
    while True:
        current = clock()
        remaining = min(deadline, body_deadline) - current
        if remaining <= 0:
            raise AdmissionError("diagnostic body deadline expired; child left for exact-generation parent handling")
        try:
            code = child.wait(timeout=min(MAX_WAIT_S, remaining))
            if code != 0:
                raise AdmissionError(f"invocation command failed with exit {code}")
            return code
        except subprocess.TimeoutExpired:
            continue


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--identity-json", required=True, type=Path)
    p.add_argument("--receipt", required=True, type=Path)
    p.add_argument("--planned-launches", required=True, type=int)
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    try:
        spec = json.loads(a.identity_json.read_text(encoding="utf-8"))
        command = a.command[1:] if a.command and a.command[0] == "--" else a.command
        return run_admitted(spec, a.receipt, a.planned_launches, command)
    except (AdmissionError, OSError, json.JSONDecodeError) as e:
        p.error(str(e))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

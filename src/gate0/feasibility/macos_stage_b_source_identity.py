"""Executed-source identity for the Gate-0 Stage-B envelope (§30).

The identity records **which bytes actually ran**: the closed module scope for
the execution mode, each module's path and content digest, the repository
revision and dirty state, the interpreter identity, the import path, bytecode
staleness, and the pinned third-party lock.

Two distinct identities exist and must never be conflated:

* the **executed** source identity (this module's :func:`compute_source_identity`),
  produced by the sandboxed worker over its own loaded scope; and
* the **verifier** source identity (scope id ``stage-b-c2-verifier-closure.v1``),
  emitted by the verifier over its own tree.

The verifier derives its own identity from its own tree rather than trusting the
producer's claim.  Nothing here performs network, model or media I/O: the only
subprocesses are read-only ``git`` queries inside the repository.
"""
from __future__ import annotations

import hashlib
import importlib
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes
from gate0.feasibility.macos_stage_b_v3_schema import (
    GOVERNED_MODULE_NAMESPACE,
    SANDBOX_KNOWN_MODULES,
    SANDBOX_STAGE_A_MODULES,
    VERIFIER_KNOWN_MODULES,
)

__all__ = [
    "GOVERNED_MODULE_NAMESPACE", "SANDBOX_KNOWN_MODULES", "SANDBOX_STAGE_A_MODULES",
    "VERIFIER_KNOWN_MODULES", "SOURCE_SCHEMA_V1", "SOURCE_SCOPE_IDS", "VERIFIER_SCOPE_ID",
    "THIRD_PARTY_LOCK", "required_scope", "compute_source_identity",
    "source_identity_digest", "identity_problems",
]

SOURCE_SCHEMA_V1 = "stage-b-execution-source.v1"
SOURCE_SCOPE_IDS = {
    "STAGE_B_NETWORK_EVIDENCE_ONLY": "stage-b-gate0-network-only-closure.v1",
    "STAGE_A_AND_STAGE_B": "stage-b-gate0-sandbox-closure.v1",
}
VERIFIER_SCOPE_ID = "stage-b-c2-verifier-closure.v1"
THIRD_PARTY_LOCK = "requirements/gate0-macos-stage-a.lock"

# The declared closed set of governed modules that may legitimately load
# transitively for a mode, beyond that mode's required scope.  Declaring this
# explicitly is what makes an *undeclared* governed module detectable.
_ALLOWED_TRANSITIVE = {
    "STAGE_B_NETWORK_EVIDENCE_ONLY": frozenset({
        "gate0.feasibility.macos_stage_b_v3_schema",
        "gate0.feasibility.macos_stage_b_source_identity",
    }),
    "STAGE_A_AND_STAGE_B": frozenset({
        "gate0.feasibility.macos_stage_b_v3_schema",
        "gate0.feasibility.macos_stage_b_source_identity",
    }),
}


def required_scope(mode: str) -> frozenset[str]:
    """The closed governed-module scope for an execution mode."""
    if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY":
        return SANDBOX_KNOWN_MODULES
    if mode == "STAGE_A_AND_STAGE_B":
        return SANDBOX_KNOWN_MODULES | SANDBOX_STAGE_A_MODULES
    raise ValueError(f"INVALID_EXECUTION_MODE:{mode!r}")


def _allowed_transitive(mode: str) -> frozenset[str]:
    return _ALLOWED_TRANSITIVE[mode]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _digest_tree(directory: Path) -> str:
    """Content digest of a directory tree (used for namespace packages)."""
    digest = hashlib.sha256()
    for child in sorted((p for p in directory.rglob("*") if p.is_file()), key=str):
        if "__pycache__" in child.parts:
            continue
        digest.update(str(child.relative_to(directory)).encode("utf-8"))
        digest.update(_sha256(child).encode("utf-8"))
    return digest.hexdigest()


def _module_entries(root: Path, scope: frozenset[str]) -> list[dict[str, str]]:
    """Resolve, load and digest every module in the declared scope.

    A scoped module that cannot be resolved at all is ``SOURCE_MODULE_UNLOADED``
    -- an unverifiable executed source is never silently omitted from the
    identity.  A PEP 420 **namespace package** (``gate0`` and ``gate0.contracts``
    have no ``__init__.py``) has no ``__file__``; it is recorded by its package
    directory and a digest over that tree rather than being skipped.
    """
    entries: list[dict[str, str]] = []
    for name in sorted(scope):
        module = sys.modules.get(name)
        if module is None:
            try:
                module = importlib.import_module(name)
            except Exception as exc:  # noqa: BLE001 - any load failure fails closed
                raise ValueError(f"SOURCE_MODULE_UNLOADED:{name}:{exc}") from exc
        path = getattr(module, "__file__", None)
        if path:
            resolved = Path(path).resolve()
            digest = _sha256(resolved)
        else:
            directories = [Path(p).resolve() for p in (getattr(module, "__path__", None) or [])]
            if not directories:
                raise ValueError(f"SOURCE_MODULE_UNLOADED:{name}")
            resolved = directories[0]
            digest = _digest_tree(resolved)
        try:
            relative = str(resolved.relative_to(root))
        except ValueError as exc:
            raise ValueError(f"SOURCE_MODULE_OUTSIDE_REPO:{name}") from exc
        entries.append({"module": name, "path": relative, "sha256": digest})
    return entries


def _git(root: Path, *args: str) -> str:
    """Read-only git query.  Never mutates the repository."""
    completed = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                               text=True, check=False)
    return completed.stdout


def _git_rev(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD").strip() or "NOT_OBSERVED"


def _git_dirty(root: Path, modules: list[Mapping[str, str]]) -> bool:
    """True when a *scoped* source path has uncommitted tracked changes."""
    paths = sorted({entry["path"] for entry in modules})
    if not paths:
        return False
    out = _git(root, "status", "--porcelain", "--", *paths)
    return bool(out.strip())


def _pycache_present(modules: list[Mapping[str, str]]) -> bool:
    root = _repo_root()
    for entry in modules:
        if (root / entry["path"]).parent.joinpath("__pycache__").is_dir():
            return True
    return False


def source_identity_digest(identity: Mapping[str, Any]) -> str:
    """Aggregate digest over the schema, scope id and per-module digests."""
    payload = {"source_schema": identity["source_schema"],
               "module_scope_id": identity["module_scope_id"],
               "modules": identity["modules"]}
    return "sha256:" + hashlib.sha256(canonical_bytes(payload)).hexdigest()


def compute_source_identity(*, mode: str, repo_root: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Build the executed-source identity for ``mode``."""
    root = Path(repo_root).resolve() if repo_root is not None else _repo_root()
    scope = required_scope(mode)
    modules = _module_entries(root, scope)
    loaded = {name for name in sys.modules if name.startswith(GOVERNED_MODULE_NAMESPACE)}
    lock_path = root / THIRD_PARTY_LOCK
    identity: dict[str, Any] = {
        "source_schema": SOURCE_SCHEMA_V1,
        "module_scope_id": SOURCE_SCOPE_IDS[mode],
        "repo_root": str(root),
        "modules": modules,
        "unexpected_modules": sorted(loaded - scope - _allowed_transitive(mode)),
        "git_commit_sha": _git_rev(root),
        "git_dirty_in_scope": _git_dirty(root, modules),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "sys_path": list(sys.path),
        "pythonpath_entries": [e for e in os.environ.get("PYTHONPATH", "").split(os.pathsep) if e],
        "pycache_present": _pycache_present(modules),
        "third_party_in_scope": False,
        "third_party_lock": {"path": THIRD_PARTY_LOCK,
                             "sha256": _sha256(lock_path) if lock_path.is_file() else "NOT_OBSERVED"},
    }
    identity["source_digest"] = source_identity_digest(identity)
    return identity


def identity_problems(observed: Mapping[str, Any],
                      expected: Mapping[str, Any] | None = None) -> list[str]:
    """A sorted list of problems drawn from a closed vocabulary."""
    problems: list[str] = []
    if expected is not None:
        observed_set = {entry["module"] for entry in observed.get("modules", [])}
        expected_set = {entry["module"] for entry in expected.get("modules", [])}
        if observed_set != expected_set:
            problems.append("MODULE_SET_DIVERGENCE")
        if source_identity_digest(observed) != source_identity_digest(expected):
            problems.append("SOURCE_DIGEST_MISMATCH")
    for name in observed.get("unexpected_modules", []):
        problems.append(f"UNEXPECTED_MODULE:{name}")
    if observed.get("git_dirty_in_scope"):
        problems.append("DIRTY_SOURCE_SCOPE")
    if observed.get("pycache_present"):
        problems.append("STALE_BYTECODE")
    return sorted(problems)

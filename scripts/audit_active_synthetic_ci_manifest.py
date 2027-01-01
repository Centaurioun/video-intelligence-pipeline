#!/usr/bin/env python3
"""Fail-closed auditor and shard resolver for ACTIVE_SYNTHETIC_CI_MANIFEST.json.

Scans ``tests/**/test_*.py`` and ``experiments/persistent_local_index/tests/test_*.py``
(excluding configured parked prefixes such as ``tests/gate3/``) and verifies 1:1
coverage against the versioned JSON manifest.
Exits non-zero on any unclassified active test module, dangling manifest path,
duplicate entry, parked path inclusion, invalid or inconsistent tier/shard/
workflow assignment, empty shard, or missing rationale for non-sharded tiers.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from _active_synthetic_ci_manifest_rules import (
    VALID_TIERS,
    check_coverage_and_shards,
    check_header,
    collect_manifest_paths,
    has_prefix,
    parse_dedicated_workflows,
    parse_excluded_prefixes,
    parse_lockfile_packages,
    parse_shards,
)

DEFAULT_MANIFEST_REL = "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"


def _is_active_test_file(
    repo_root: Path,
    path: Path,
    excluded_prefixes: tuple[str, ...],
) -> str | None:
    if not path.is_file():
        return None
    rel = path.relative_to(repo_root).as_posix()
    return None if has_prefix(rel, excluded_prefixes) else rel


def discover_active_test_modules(
    repo_root: Path,
    excluded_prefixes: tuple[str, ...],
) -> list[str]:
    """Return sorted POSIX-relative paths of all active non-parked test_*.py files."""
    tests_dir = repo_root / "tests"
    if not tests_dir.is_dir():
        raise FileNotFoundError(f"tests directory not found: {tests_dir}")

    search_dirs = [tests_dir]
    for extra_rel in (
        Path("experiments") / "persistent_local_index" / "tests",
        Path("apps") / "macos" / "VIPModelGroup" / "Tools",
    ):
        extra_dir = repo_root / extra_rel
        if extra_dir.is_dir():
            search_dirs.append(extra_dir)

    discovered = [
        rel
        for search_dir in search_dirs
        for path in sorted(search_dir.rglob("test_*.py"))
        if (rel := _is_active_test_file(repo_root, path, excluded_prefixes)) is not None
    ]
    return sorted(discovered)


def _load_manifest_payload(manifest_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    if not manifest_path.is_file():
        return None, [f"manifest file not found: {manifest_path}"]
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"failed to parse manifest JSON: {exc}"]
    if not isinstance(payload, dict):
        return None, ["manifest root must be a JSON object"]
    return payload, []


def _initial_summary(manifest_path: Path) -> dict[str, Any]:
    return {
        "manifest_path": manifest_path.as_posix(),
        "total_discovered": 0,
        "total_manifest_modules": 0,
        "tier_counts": {tier: 0 for tier in VALID_TIERS},
        "shard_counts": {},
        "unclassified": [],
        "dangling": [],
    }


def _audit_loaded_manifest(
    repo_root: Path,
    manifest_path: Path,
) -> tuple[list[str], dict[str, Any], dict[str, Any] | None]:
    summary = _initial_summary(manifest_path)
    payload, errors = _load_manifest_payload(manifest_path)
    if payload is None:
        return errors, summary, None

    check_header(payload, errors)
    excluded_prefixes = parse_excluded_prefixes(payload, errors)
    valid_shards = parse_shards(payload, errors)
    summary["shard_counts"] = {shard_id: 0 for shard_id in valid_shards}
    valid_workflows = parse_dedicated_workflows(repo_root, payload, errors)
    pinned_packages = parse_lockfile_packages(repo_root, payload, errors)

    modules_raw = payload.get("modules")
    if not isinstance(modules_raw, list):
        errors.append("modules must be a JSON list")
        return errors, summary, payload

    try:
        discovered = discover_active_test_modules(repo_root, excluded_prefixes)
    except FileNotFoundError as exc:
        errors.append(str(exc))
        return errors, summary, payload

    summary["total_discovered"] = len(discovered)
    context = {
        "excluded_prefixes": excluded_prefixes,
        "valid_shards": valid_shards,
        "valid_workflows": valid_workflows,
        "pinned_packages": pinned_packages,
        "tier_counts": summary["tier_counts"],
        "shard_counts": summary["shard_counts"],
    }
    manifest_paths = collect_manifest_paths(modules_raw, context, errors)
    summary["total_manifest_modules"] = len(manifest_paths)
    check_coverage_and_shards(discovered, manifest_paths, summary, errors)
    return errors, summary, payload


def audit_manifest(repo_root: Path, manifest_path: Path) -> tuple[list[str], dict[str, Any]]:
    """Validate manifest integrity and 1:1 active test coverage.

    Returns ``(errors, summary)``. An empty ``errors`` list indicates a clean pass.
    """
    errors, summary, _ = _audit_loaded_manifest(repo_root, manifest_path)
    return errors, summary


def _resolve_shard_paths(payload: dict[str, Any], shard_id: str) -> list[str]:
    return sorted(entry["test_path"] for entry in payload["modules"] if entry.get("shard") == shard_id)


def _find_missing_paths(repo_root: Path, paths: list[str]) -> list[str]:
    return [f"resolved shard path missing on disk: {rel}" for rel in paths if not (repo_root / rel).is_file()]


def list_shard_modules(repo_root: Path, manifest_path: Path, shard_id: str) -> tuple[list[str], list[str]]:
    """Audit manifest fail-closed and return ``(errors, test_paths)`` for ``shard_id``.

    Resolves paths from the single validated manifest snapshot returned by
    ``_audit_loaded_manifest`` (no second disk read) and assumes an immutable
    repository checkout between audit and pytest execution.
    """
    errors, _, payload = _audit_loaded_manifest(repo_root, manifest_path)
    if errors:
        return errors, []
    assert payload is not None
    if shard_id not in payload.get("shards", {}):
        return [f"unknown shard id: {shard_id!r}"], []
    paths = _resolve_shard_paths(payload, shard_id)
    if not paths:
        return [f"shard {shard_id!r} resolved to zero test modules"], []
    missing_errors = _find_missing_paths(repo_root, paths)
    return (missing_errors, []) if missing_errors else ([], paths)


def _write_lines_atomically(output_file: Path, lines: list[str]) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(lines) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".shard-list-", dir=str(output_file.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, output_file)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _emit_stderr_lines(lines: list[str], prefix: str = "") -> None:
    for line in lines:
        print(f"{prefix}{line}", file=sys.stderr)


def _run_audit_cli(repo_root: Path, manifest_path: Path, as_json: bool) -> int:
    errors, summary = audit_manifest(repo_root, manifest_path)
    if as_json:
        print(json.dumps({"ok": not errors, "errors": errors, "summary": summary}, indent=2, sort_keys=True))
        return 1 if errors else 0
    if errors:
        print("ACTIVE SYNTHETIC CI MANIFEST AUDIT FAILED:", file=sys.stderr)
        _emit_stderr_lines(errors, prefix="  - ")
        return 1
    print(
        f"PASS: {summary['total_manifest_modules']}/{summary['total_discovered']} active test modules "
        f"classified (tiers={summary['tier_counts']}, shards={summary['shard_counts']})"
    )
    return 0


def _run_list_shard_cli(
    repo_root: Path,
    manifest_path: Path,
    shard_id: str,
    output_file: Path | None,
) -> int:
    errors, paths = list_shard_modules(repo_root, manifest_path, shard_id)
    if errors:
        _emit_stderr_lines(errors, prefix="ERROR: ")
        return 1
    if output_file is not None:
        _write_lines_atomically(output_file, paths)
        return 0
    print("\n".join(paths))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json and resolve CI shard test lists."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Verify 1:1 active test coverage against the manifest.")
    p_audit.add_argument("--repo-root", type=Path, default=Path("."))
    p_audit.add_argument("--manifest", type=Path, default=None)
    p_audit.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")

    p_shard = sub.add_parser("list-shard", help="Audit manifest and emit sorted test paths for a shard.")
    p_shard.add_argument("--repo-root", type=Path, default=Path("."))
    p_shard.add_argument("--manifest", type=Path, default=None)
    p_shard.add_argument("--shard", required=True, help="Shard identifier declared in manifest.shards.")
    p_shard.add_argument(
        "--output-file",
        type=Path,
        default=None,
        help="Atomically write validated shard paths to this file instead of stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    repo_root = args.repo_root.resolve()
    manifest_path = args.manifest.resolve() if args.manifest is not None else (repo_root / DEFAULT_MANIFEST_REL)
    if args.command == "audit":
        return _run_audit_cli(repo_root, manifest_path, args.json)
    return _run_list_shard_cli(repo_root, manifest_path, args.shard, args.output_file)


if __name__ == "__main__":
    raise SystemExit(main())

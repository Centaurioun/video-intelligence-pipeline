#!/usr/bin/env python3
"""Fail-closed auditor and shard resolver for ACTIVE_SYNTHETIC_CI_MANIFEST.json.

Scans ``tests/**/test_*.py`` (excluding configured parked prefixes such as
``tests/gate3/``) and verifies 1:1 coverage against the versioned JSON manifest.
Exits non-zero on any unclassified active test module, dangling manifest path,
duplicate entry, parked path inclusion, invalid tier/shard, or missing rationale
for non-Linux tiers.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_MANIFEST_REL = "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
VALID_TIERS = (
    "linux-synthetic-fast",
    "linux-synthetic-media",
    "macos-native",
    "manual-qualification",
)
LINUX_TIERS = frozenset({"linux-synthetic-fast", "linux-synthetic-media"})
NON_LINUX_TIERS = frozenset({"macos-native", "manual-qualification"})


def discover_active_test_modules(
    repo_root: Path,
    excluded_prefixes: tuple[str, ...],
) -> list[str]:
    """Return sorted POSIX-relative paths of all active non-parked test_*.py files."""
    tests_dir = repo_root / "tests"
    if not tests_dir.is_dir():
        raise FileNotFoundError(f"tests directory not found: {tests_dir}")

    discovered: list[str] = []
    for path in sorted(tests_dir.rglob("test_*.py")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root).as_posix()
        if any(rel.startswith(prefix) for prefix in excluded_prefixes):
            continue
        discovered.append(rel)
    return sorted(discovered)


def audit_manifest(repo_root: Path, manifest_path: Path) -> tuple[list[str], dict[str, Any]]:
    """Validate manifest integrity and 1:1 active test coverage.

    Returns ``(errors, summary)``. An empty ``errors`` list indicates a clean pass.
    """
    errors: list[str] = []
    summary: dict[str, Any] = {
        "manifest_path": manifest_path.as_posix(),
        "total_discovered": 0,
        "total_manifest_modules": 0,
        "tier_counts": {tier: 0 for tier in VALID_TIERS},
        "shard_counts": {},
        "unclassified": [],
        "dangling": [],
    }

    if not manifest_path.is_file():
        errors.append(f"manifest file not found: {manifest_path}")
        return errors, summary

    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"failed to parse manifest JSON: {exc}")
        return errors, summary

    if not isinstance(payload, dict):
        errors.append("manifest root must be a JSON object")
        return errors, summary

    if payload.get("schema_version") != 1:
        errors.append(f"unsupported schema_version: {payload.get('schema_version')!r} (expected 1)")

    for key in ("lane_id", "owner_repository", "python_versions", "excluded_prefixes", "tiers", "shards", "modules"):
        if key not in payload:
            errors.append(f"missing required top-level key: {key}")

    excluded_raw = payload.get("excluded_prefixes", [])
    if not isinstance(excluded_raw, list) or not all(isinstance(p, str) and p for p in excluded_raw):
        errors.append("excluded_prefixes must be a list of non-empty strings")
        excluded_prefixes: tuple[str, ...] = ("tests/gate3/",)
    else:
        excluded_prefixes = tuple(excluded_raw)

    shards_raw = payload.get("shards", {})
    valid_shards: dict[str, str] = {}
    if not isinstance(shards_raw, dict) or not shards_raw:
        errors.append("shards must be a non-empty JSON object mapping shard_id -> definition")
    else:
        for shard_id, shard_def in shards_raw.items():
            if not isinstance(shard_def, dict) or shard_def.get("tier") not in LINUX_TIERS:
                errors.append(f"shard {shard_id!r} must declare a valid Linux tier in {sorted(LINUX_TIERS)}")
            else:
                valid_shards[shard_id] = shard_def["tier"]
                summary["shard_counts"][shard_id] = 0

    modules_raw = payload.get("modules")
    if not isinstance(modules_raw, list):
        errors.append("modules must be a JSON list")
        return errors, summary

    try:
        discovered = discover_active_test_modules(repo_root, excluded_prefixes)
    except FileNotFoundError as exc:
        errors.append(str(exc))
        return errors, summary

    discovered_set = set(discovered)
    summary["total_discovered"] = len(discovered)

    seen_paths: set[str] = set()
    manifest_paths: list[str] = []

    for idx, entry in enumerate(modules_raw):
        if not isinstance(entry, dict):
            errors.append(f"modules[{idx}] must be a JSON object")
            continue

        test_path = entry.get("test_path")
        tier = entry.get("tier")
        shard = entry.get("shard")
        rationale = entry.get("rationale")

        if not isinstance(test_path, str) or not test_path.startswith("tests/") or not test_path.endswith(".py"):
            errors.append(f"modules[{idx}] has invalid test_path: {test_path!r}")
            continue

        if any(test_path.startswith(prefix) for prefix in excluded_prefixes):
            errors.append(f"modules[{idx}] includes excluded/parked path: {test_path}")

        if test_path in seen_paths:
            errors.append(f"duplicate test_path in manifest: {test_path}")
        else:
            seen_paths.add(test_path)
            manifest_paths.append(test_path)

        if tier not in VALID_TIERS:
            errors.append(f"{test_path}: invalid tier {tier!r} (allowed: {', '.join(VALID_TIERS)})")
            continue

        summary["tier_counts"][tier] += 1

        if tier in LINUX_TIERS:
            if not isinstance(shard, str) or shard not in valid_shards:
                errors.append(f"{test_path}: Linux tier {tier!r} requires a valid shard id (got {shard!r})")
            elif valid_shards[shard] != tier:
                errors.append(
                    f"{test_path}: shard {shard!r} belongs to tier {valid_shards[shard]!r}, not {tier!r}"
                )
            else:
                summary["shard_counts"][shard] += 1
        elif tier in NON_LINUX_TIERS:
            if shard is not None:
                errors.append(f"{test_path}: non-Linux tier {tier!r} must have shard=null (got {shard!r})")
            if not isinstance(rationale, str) or not rationale.strip():
                errors.append(f"{test_path}: non-Linux tier {tier!r} requires a non-empty rationale")

    summary["total_manifest_modules"] = len(manifest_paths)

    if manifest_paths != sorted(manifest_paths):
        errors.append("manifest modules list must be sorted lexicographically by test_path")

    unclassified = sorted(discovered_set - seen_paths)
    dangling = sorted(seen_paths - discovered_set)
    summary["unclassified"] = unclassified
    summary["dangling"] = dangling

    for path in unclassified:
        errors.append(f"unclassified active test module (missing from manifest): {path}")
    for path in dangling:
        errors.append(f"dangling manifest entry (file does not exist on disk): {path}")

    for shard_id, count in summary["shard_counts"].items():
        if count == 0:
            errors.append(f"shard {shard_id!r} has zero assigned test modules")

    return errors, summary


def list_shard_modules(repo_root: Path, manifest_path: Path, shard_id: str) -> tuple[list[str], list[str]]:
    """Audit manifest fail-closed and return ``(errors, test_paths)`` for ``shard_id``."""
    errors, _ = audit_manifest(repo_root, manifest_path)
    if errors:
        return errors, []

    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if shard_id not in payload.get("shards", {}):
        return [f"unknown shard id: {shard_id!r}"], []

    paths = sorted(
        entry["test_path"]
        for entry in payload["modules"]
        if entry.get("shard") == shard_id
    )
    if not paths:
        return [f"shard {shard_id!r} resolved to zero test modules"], []
    return [], paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json and resolve CI shard test lists."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Verify 1:1 active test coverage against the manifest.")
    p_audit.add_argument("--repo-root", type=Path, default=Path("."))
    p_audit.add_argument("--manifest", type=Path, default=None)
    p_audit.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")

    p_shard = sub.add_parser("list-shard", help="Audit manifest and print sorted test paths for a shard.")
    p_shard.add_argument("--repo-root", type=Path, default=Path("."))
    p_shard.add_argument("--manifest", type=Path, default=None)
    p_shard.add_argument("--shard", required=True, help="Shard identifier declared in manifest.shards.")

    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    manifest_path = (
        args.manifest.resolve()
        if args.manifest is not None
        else (repo_root / DEFAULT_MANIFEST_REL)
    )

    if args.command == "audit":
        errors, summary = audit_manifest(repo_root, manifest_path)
        if args.json:
            print(json.dumps({"ok": not errors, "errors": errors, "summary": summary}, indent=2, sort_keys=True))
        else:
            if errors:
                print("ACTIVE SYNTHETIC CI MANIFEST AUDIT FAILED:", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
            else:
                print(
                    f"PASS: {summary['total_manifest_modules']}/{summary['total_discovered']} active test modules "
                    f"classified (tiers={summary['tier_counts']}, shards={summary['shard_counts']})"
                )
        return 1 if errors else 0

    if args.command == "list-shard":
        errors, paths = list_shard_modules(repo_root, manifest_path, args.shard)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        for path in paths:
            print(path)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

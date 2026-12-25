#!/usr/bin/env python3
"""Fail-closed auditor and shard resolver for ACTIVE_SYNTHETIC_CI_MANIFEST.json.

Scans ``tests/**/test_*.py`` (excluding configured parked prefixes such as
``tests/gate3/``) and verifies 1:1 coverage against the versioned JSON manifest.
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

DEFAULT_MANIFEST_REL = "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
VALID_TIERS = (
    "linux-synthetic-fast",
    "linux-synthetic-media",
    "linux-dedicated-workflow",
    "macos-native",
    "manual-qualification",
)
LINUX_SHARD_TIERS = frozenset({"linux-synthetic-fast", "linux-synthetic-media"})
NON_LINUX_TIERS = frozenset({"macos-native", "manual-qualification"})
REQUIRED_TOP_LEVEL_KEYS = (
    "lane_id",
    "owner_repository",
    "python_versions",
    "excluded_prefixes",
    "tiers",
    "shards",
    "dedicated_workflows",
    "modules",
)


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
        if _has_prefix(rel, excluded_prefixes):
            continue
        discovered.append(rel)
    return sorted(discovered)


def _has_prefix(rel_path: str, prefixes: tuple[str, ...]) -> bool:
    for prefix in prefixes:
        if rel_path.startswith(prefix):
            return True
    return False


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_valid_test_path(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return value.startswith("tests/") and value.endswith(".py")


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


def _parse_excluded_prefixes(payload: dict[str, Any], errors: list[str]) -> tuple[str, ...]:
    excluded_raw = payload.get("excluded_prefixes")
    if isinstance(excluded_raw, list) and all(_is_nonempty_str(item) for item in excluded_raw):
        return tuple(excluded_raw)
    errors.append("excluded_prefixes must be a list of non-empty strings")
    return ("tests/gate3/",)


def _parse_shards(payload: dict[str, Any], errors: list[str]) -> dict[str, str]:
    shards_raw = payload.get("shards")
    if not isinstance(shards_raw, dict) or not shards_raw:
        errors.append("shards must be a non-empty JSON object mapping shard_id -> definition")
        return {}
    valid_shards: dict[str, str] = {}
    for shard_id, shard_def in shards_raw.items():
        tier = shard_def.get("tier") if isinstance(shard_def, dict) else None
        if tier not in LINUX_SHARD_TIERS:
            errors.append(f"shard {shard_id!r} must declare a valid Linux tier in {sorted(LINUX_SHARD_TIERS)}")
        else:
            valid_shards[shard_id] = tier
    return valid_shards


def _parse_dedicated_workflows(
    repo_root: Path,
    payload: dict[str, Any],
    errors: list[str],
) -> dict[str, str]:
    workflows_raw = payload.get("dedicated_workflows")
    if not isinstance(workflows_raw, dict):
        errors.append("dedicated_workflows must be a JSON object")
        return {}
    valid_workflows: dict[str, str] = {}
    for wf_rel, wf_def in workflows_raw.items():
        prefix = _validate_dedicated_workflow_entry(repo_root, wf_rel, wf_def, errors)
        if prefix is not None:
            valid_workflows[wf_rel] = prefix
    return valid_workflows


def _validate_dedicated_workflow_entry(
    repo_root: Path,
    wf_rel: str,
    wf_def: Any,
    errors: list[str],
) -> str | None:
    if not isinstance(wf_def, dict):
        errors.append(f"dedicated workflow {wf_rel!r} must be a JSON object")
        return None
    prefix = wf_def.get("covered_prefix")
    expected_cmd = wf_def.get("expected_command")
    if not _is_nonempty_str(prefix) or not _is_nonempty_str(expected_cmd):
        errors.append(f"dedicated workflow {wf_rel!r} requires covered_prefix and expected_command")
        return None
    wf_path = repo_root / wf_rel
    if not wf_path.is_file():
        errors.append(f"dedicated workflow file not found: {wf_rel}")
        return None
    if expected_cmd not in wf_path.read_text(encoding="utf-8"):
        errors.append(f"dedicated workflow {wf_rel!r} missing expected command: {expected_cmd!r}")
        return None
    return prefix


def _validate_sharded_entry(
    entry: dict[str, Any],
    valid_shards: dict[str, str],
    shard_counts: dict[str, int],
    errors: list[str],
) -> None:
    test_path = entry["test_path"]
    tier = entry["tier"]
    shard = entry.get("shard")
    if entry.get("workflow") is not None:
        errors.append(f"{test_path}: sharded tier {tier!r} must not declare workflow")
    if not isinstance(shard, str) or shard not in valid_shards:
        errors.append(f"{test_path}: Linux tier {tier!r} requires a valid shard id (got {shard!r})")
        return
    if valid_shards[shard] != tier:
        errors.append(f"{test_path}: shard {shard!r} belongs to tier {valid_shards[shard]!r}, not {tier!r}")
        return
    shard_counts[shard] += 1


def _validate_dedicated_entry(
    entry: dict[str, Any],
    valid_workflows: dict[str, str],
    errors: list[str],
) -> None:
    test_path = entry["test_path"]
    if entry.get("shard") is not None:
        errors.append(f"{test_path}: linux-dedicated-workflow must have shard=null")
    workflow = entry.get("workflow")
    if not isinstance(workflow, str) or workflow not in valid_workflows:
        errors.append(f"{test_path}: linux-dedicated-workflow requires a valid workflow (got {workflow!r})")
    elif not test_path.startswith(valid_workflows[workflow]):
        errors.append(
            f"{test_path}: outside covered_prefix {valid_workflows[workflow]!r} of {workflow!r}"
        )
    if not _is_nonempty_str(entry.get("rationale")):
        errors.append(f"{test_path}: linux-dedicated-workflow requires a non-empty rationale")


def _validate_non_linux_entry(entry: dict[str, Any], errors: list[str]) -> None:
    test_path = entry["test_path"]
    tier = entry["tier"]
    if entry.get("shard") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must have shard=null (got {entry.get('shard')!r})")
    if entry.get("workflow") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must not declare workflow")
    if not _is_nonempty_str(entry.get("rationale")):
        errors.append(f"{test_path}: non-Linux tier {tier!r} requires a non-empty rationale")


def _dispatch_tier_validation(
    entry: dict[str, Any],
    tier: str,
    context: dict[str, Any],
    errors: list[str],
) -> None:
    if tier in LINUX_SHARD_TIERS:
        _validate_sharded_entry(entry, context["valid_shards"], context["shard_counts"], errors)
    elif tier == "linux-dedicated-workflow":
        _validate_dedicated_entry(entry, context["valid_workflows"], errors)
    else:
        _validate_non_linux_entry(entry, errors)


def _validate_module_entry(
    entry: Any,
    idx: int,
    context: dict[str, Any],
    errors: list[str],
) -> str | None:
    if not isinstance(entry, dict):
        errors.append(f"modules[{idx}] must be a JSON object")
        return None
    test_path = entry.get("test_path")
    if not _is_valid_test_path(test_path):
        errors.append(f"modules[{idx}] has invalid test_path: {test_path!r}")
        return None
    if _has_prefix(test_path, context["excluded_prefixes"]):
        errors.append(f"modules[{idx}] includes excluded/parked path: {test_path}")
    tier = entry.get("tier")
    if tier not in VALID_TIERS:
        errors.append(f"{test_path}: invalid tier {tier!r} (allowed: {', '.join(VALID_TIERS)})")
        return test_path
    context["tier_counts"][tier] += 1
    _dispatch_tier_validation(entry, tier, context, errors)
    return test_path


def _check_header(payload: dict[str, Any], errors: list[str]) -> None:
    if payload.get("schema_version") != 1:
        errors.append(f"unsupported schema_version: {payload.get('schema_version')!r} (expected 1)")
    for key in REQUIRED_TOP_LEVEL_KEYS:
        if key not in payload:
            errors.append(f"missing required top-level key: {key}")


def _check_coverage_and_shards(
    discovered: list[str],
    manifest_paths: list[str],
    summary: dict[str, Any],
    errors: list[str],
) -> None:
    if manifest_paths != sorted(manifest_paths):
        errors.append("manifest modules list must be sorted lexicographically by test_path")
    discovered_set = set(discovered)
    seen_set = set(manifest_paths)
    unclassified = sorted(discovered_set - seen_set)
    dangling = sorted(seen_set - discovered_set)
    summary["unclassified"] = unclassified
    summary["dangling"] = dangling
    for path in unclassified:
        errors.append(f"unclassified active test module (missing from manifest): {path}")
    for path in dangling:
        errors.append(f"dangling manifest entry (file does not exist on disk): {path}")
    for shard_id, count in summary["shard_counts"].items():
        if count == 0:
            errors.append(f"shard {shard_id!r} has zero assigned test modules")


def audit_manifest(repo_root: Path, manifest_path: Path) -> tuple[list[str], dict[str, Any]]:
    """Validate manifest integrity and 1:1 active test coverage.

    Returns ``(errors, summary)``. An empty ``errors`` list indicates a clean pass.
    """
    summary: dict[str, Any] = {
        "manifest_path": manifest_path.as_posix(),
        "total_discovered": 0,
        "total_manifest_modules": 0,
        "tier_counts": {tier: 0 for tier in VALID_TIERS},
        "shard_counts": {},
        "unclassified": [],
        "dangling": [],
    }
    payload, errors = _load_manifest_payload(manifest_path)
    if payload is None:
        return errors, summary

    _check_header(payload, errors)
    excluded_prefixes = _parse_excluded_prefixes(payload, errors)
    valid_shards = _parse_shards(payload, errors)
    summary["shard_counts"] = {shard_id: 0 for shard_id in valid_shards}
    valid_workflows = _parse_dedicated_workflows(repo_root, payload, errors)

    modules_raw = payload.get("modules")
    if not isinstance(modules_raw, list):
        errors.append("modules must be a JSON list")
        return errors, summary

    try:
        discovered = discover_active_test_modules(repo_root, excluded_prefixes)
    except FileNotFoundError as exc:
        errors.append(str(exc))
        return errors, summary

    summary["total_discovered"] = len(discovered)
    manifest_paths = _collect_manifest_paths(
        modules_raw,
        {
            "excluded_prefixes": excluded_prefixes,
            "valid_shards": valid_shards,
            "valid_workflows": valid_workflows,
            "tier_counts": summary["tier_counts"],
            "shard_counts": summary["shard_counts"],
        },
        errors,
    )
    summary["total_manifest_modules"] = len(manifest_paths)
    _check_coverage_and_shards(discovered, manifest_paths, summary, errors)
    return errors, summary


def _collect_manifest_paths(
    modules_raw: list[Any],
    context: dict[str, Any],
    errors: list[str],
) -> list[str]:
    seen_paths: set[str] = set()
    manifest_paths: list[str] = []
    for idx, entry in enumerate(modules_raw):
        test_path = _validate_module_entry(entry, idx, context, errors)
        if test_path is None:
            continue
        if test_path in seen_paths:
            errors.append(f"duplicate test_path in manifest: {test_path}")
        else:
            seen_paths.add(test_path)
            manifest_paths.append(test_path)
    return manifest_paths


def _resolve_shard_paths(payload: dict[str, Any], shard_id: str) -> list[str]:
    return sorted(entry["test_path"] for entry in payload["modules"] if entry.get("shard") == shard_id)


def _find_missing_paths(repo_root: Path, paths: list[str]) -> list[str]:
    return [f"resolved shard path missing on disk: {rel}" for rel in paths if not (repo_root / rel).is_file()]


def list_shard_modules(repo_root: Path, manifest_path: Path, shard_id: str) -> tuple[list[str], list[str]]:
    """Audit manifest fail-closed and return ``(errors, test_paths)`` for ``shard_id``."""
    errors, _ = audit_manifest(repo_root, manifest_path)
    if errors:
        return errors, []
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if shard_id not in payload.get("shards", {}):
        return [f"unknown shard id: {shard_id!r}"], []
    paths = _resolve_shard_paths(payload, shard_id)
    if not paths:
        return [f"shard {shard_id!r} resolved to zero test modules"], []
    missing_errors = _find_missing_paths(repo_root, paths)
    if missing_errors:
        return missing_errors, []
    return [], paths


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


def _run_audit_cli(repo_root: Path, manifest_path: Path, as_json: bool) -> int:
    errors, summary = audit_manifest(repo_root, manifest_path)
    if as_json:
        print(json.dumps({"ok": not errors, "errors": errors, "summary": summary}, indent=2, sort_keys=True))
        return 1 if errors else 0
    if errors:
        print("ACTIVE SYNTHETIC CI MANIFEST AUDIT FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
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
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if output_file is not None:
        _write_lines_atomically(output_file, paths)
    else:
        for path in paths:
            print(path)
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

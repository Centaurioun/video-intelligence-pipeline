"""Validation rules for docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json."""
from __future__ import annotations

from pathlib import Path
from typing import Any

VALID_TIERS = (
    "linux-synthetic-fast",
    "linux-synthetic-media",
    "linux-dedicated-workflow",
    "macos-native",
    "manual-qualification",
)
LINUX_SHARD_TIERS = frozenset({"linux-synthetic-fast", "linux-synthetic-media"})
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


def has_prefix(rel_path: str, prefixes: tuple[str, ...]) -> bool:
    return any(rel_path.startswith(prefix) for prefix in prefixes)


def is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_valid_test_path(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("tests/") and value.endswith(".py")


def check_header(payload: dict[str, Any], errors: list[str]) -> None:
    if payload.get("schema_version") != 1:
        errors.append(f"unsupported schema_version: {payload.get('schema_version')!r} (expected 1)")
    missing_keys = [key for key in REQUIRED_TOP_LEVEL_KEYS if key not in payload]
    errors.extend(f"missing required top-level key: {key}" for key in missing_keys)


_TOKEN_STRIP_CHARS = ".,;:()[]{}'\"`"


def _extract_tests_path_tokens(description: str) -> list[str]:
    tokens: list[str] = []
    for raw_token in description.split():
        cleaned = raw_token.strip(_TOKEN_STRIP_CHARS)
        if cleaned.startswith("tests/") and len(cleaned) > len("tests/"):
            tokens.append(cleaned)
    return tokens


def _check_repo_path_exists(
    repo_root: Path,
    rel_path: str,
    label: str,
    errors: list[str],
) -> bool:
    rel = Path(rel_path)
    if rel.is_absolute() or ".." in rel.parts:
        errors.append(f"{label} must be a repository-relative path without traversal: {rel_path}")
        return False
    if not (repo_root / rel).exists():
        errors.append(f"{label} references missing path: {rel_path}")
        return False
    return True


def parse_excluded_prefixes(
    repo_root: Path,
    payload: dict[str, Any],
    errors: list[str],
) -> tuple[str, ...]:
    excluded_raw = payload.get("excluded_prefixes")
    if isinstance(excluded_raw, list) and all(is_nonempty_str(item) for item in excluded_raw):
        for prefix in excluded_raw:
            _check_repo_path_exists(repo_root, prefix, "excluded_prefixes", errors)
        return tuple(excluded_raw)
    errors.append("excluded_prefixes must be a list of non-empty strings")
    return ("tests/gate3/",)


def parse_out_of_scope_roots(
    repo_root: Path,
    payload: dict[str, Any],
    errors: list[str],
) -> dict[str, str]:
    if "out_of_scope_roots" not in payload:
        return {}
    roots_raw = payload.get("out_of_scope_roots")
    if not isinstance(roots_raw, dict):
        errors.append("out_of_scope_roots must be a JSON object")
        return {}
    valid_roots: dict[str, str] = {}
    for root_rel, rationale in roots_raw.items():
        if not is_nonempty_str(root_rel) or not is_nonempty_str(rationale):
            errors.append(f"out_of_scope_roots entry {root_rel!r} requires a non-empty path and rationale")
            continue
        if _check_repo_path_exists(repo_root, root_rel, "out_of_scope_roots", errors):
            valid_roots[root_rel] = rationale
    return valid_roots


def _extract_shard_tier(shard_id: str, shard_def: Any, errors: list[str]) -> str | None:
    tier = shard_def.get("tier") if isinstance(shard_def, dict) else None
    if tier in LINUX_SHARD_TIERS:
        return tier
    errors.append(f"shard {shard_id!r} must declare a valid Linux tier in {sorted(LINUX_SHARD_TIERS)}")
    return None


def _check_shard_description_paths(
    repo_root: Path,
    shard_id: str,
    shard_def: Any,
    errors: list[str],
) -> None:
    if not isinstance(shard_def, dict):
        return
    description = shard_def.get("description")
    if not isinstance(description, str):
        return
    for rel_path in _extract_tests_path_tokens(description):
        _check_repo_path_exists(repo_root, rel_path, f"shard {shard_id!r} description", errors)


def parse_shards(
    repo_root: Path,
    payload: dict[str, Any],
    errors: list[str],
) -> dict[str, str]:
    shards_raw = payload.get("shards")
    if not isinstance(shards_raw, dict) or not shards_raw:
        errors.append("shards must be a non-empty JSON object mapping shard_id -> definition")
        return {}
    valid_shards: dict[str, str] = {}
    for shard_id, shard_def in shards_raw.items():
        tier = _extract_shard_tier(shard_id, shard_def, errors)
        _check_shard_description_paths(repo_root, shard_id, shard_def, errors)
        if tier is not None:
            valid_shards[shard_id] = tier
    return valid_shards


def _check_workflow_command(
    repo_root: Path,
    wf_rel: str,
    expected_cmd: str,
    errors: list[str],
) -> bool:
    wf_path = repo_root / wf_rel
    if not wf_path.is_file():
        errors.append(f"dedicated workflow file not found: {wf_rel}")
        return False
    if expected_cmd not in wf_path.read_text(encoding="utf-8"):
        errors.append(f"dedicated workflow {wf_rel!r} missing expected command: {expected_cmd!r}")
        return False
    return True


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
    if not is_nonempty_str(prefix) or not is_nonempty_str(expected_cmd):
        errors.append(f"dedicated workflow {wf_rel!r} requires covered_prefix and expected_command")
        return None
    _check_repo_path_exists(repo_root, prefix, f"dedicated workflow {wf_rel!r} covered_prefix", errors)
    if not _check_workflow_command(repo_root, wf_rel, expected_cmd, errors):
        return None
    return prefix


def parse_dedicated_workflows(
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


def _validate_dedicated_workflow_ref(
    test_path: str,
    workflow: Any,
    valid_workflows: dict[str, str],
    errors: list[str],
) -> None:
    if not isinstance(workflow, str) or workflow not in valid_workflows:
        errors.append(f"{test_path}: linux-dedicated-workflow requires a valid workflow (got {workflow!r})")
        return
    prefix = valid_workflows[workflow]
    if not test_path.startswith(prefix):
        errors.append(f"{test_path}: outside covered_prefix {prefix!r} of {workflow!r}")


def _validate_dedicated_entry(
    entry: dict[str, Any],
    valid_workflows: dict[str, str],
    errors: list[str],
) -> None:
    test_path = entry["test_path"]
    if entry.get("shard") is not None:
        errors.append(f"{test_path}: linux-dedicated-workflow must have shard=null")
    _validate_dedicated_workflow_ref(test_path, entry.get("workflow"), valid_workflows, errors)
    if not is_nonempty_str(entry.get("rationale")):
        errors.append(f"{test_path}: linux-dedicated-workflow requires a non-empty rationale")


def _validate_non_linux_entry(entry: dict[str, Any], errors: list[str]) -> None:
    test_path = entry["test_path"]
    tier = entry["tier"]
    if entry.get("shard") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must have shard=null (got {entry.get('shard')!r})")
    if entry.get("workflow") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must not declare workflow")
    if not is_nonempty_str(entry.get("rationale")):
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
    if not is_valid_test_path(test_path):
        errors.append(f"modules[{idx}] has invalid test_path: {test_path!r}")
        return None
    if has_prefix(test_path, context["excluded_prefixes"]):
        errors.append(f"modules[{idx}] includes excluded/parked path: {test_path}")
    tier = entry.get("tier")
    if tier not in VALID_TIERS:
        errors.append(f"{test_path}: invalid tier {tier!r} (allowed: {', '.join(VALID_TIERS)})")
        return test_path
    context["tier_counts"][tier] += 1
    _dispatch_tier_validation(entry, tier, context, errors)
    return test_path


def _record_manifest_path(
    test_path: str | None,
    seen_paths: set[str],
    manifest_paths: list[str],
    errors: list[str],
) -> None:
    if test_path is None:
        return
    if test_path in seen_paths:
        errors.append(f"duplicate test_path in manifest: {test_path}")
        return
    seen_paths.add(test_path)
    manifest_paths.append(test_path)


def collect_manifest_paths(
    modules_raw: list[Any],
    context: dict[str, Any],
    errors: list[str],
) -> list[str]:
    seen_paths: set[str] = set()
    manifest_paths: list[str] = []
    for idx, entry in enumerate(modules_raw):
        test_path = _validate_module_entry(entry, idx, context, errors)
        _record_manifest_path(test_path, seen_paths, manifest_paths, errors)
    return manifest_paths


def _check_nonempty_shards(shard_counts: dict[str, int], errors: list[str]) -> None:
    empty_shards = [shard_id for shard_id, count in shard_counts.items() if count == 0]
    errors.extend(f"shard {shard_id!r} has zero assigned test modules" for shard_id in empty_shards)


def check_coverage_and_shards(
    discovered: list[str],
    manifest_paths: list[str],
    summary: dict[str, Any],
    errors: list[str],
) -> None:
    if manifest_paths != sorted(manifest_paths):
        errors.append("manifest modules list must be sorted lexicographically by test_path")
    unclassified = sorted(set(discovered) - set(manifest_paths))
    dangling = sorted(set(manifest_paths) - set(discovered))
    summary["unclassified"] = unclassified
    summary["dangling"] = dangling
    errors.extend(f"unclassified active test module (missing from manifest): {path}" for path in unclassified)
    errors.extend(f"dangling manifest entry (file does not exist on disk): {path}" for path in dangling)
    _check_nonempty_shards(summary["shard_counts"], errors)

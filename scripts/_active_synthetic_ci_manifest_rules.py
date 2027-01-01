"""Validation rules for docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json."""
from __future__ import annotations

import operator
import re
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


ACTIVE_TEST_ROOTS = (
    "apps/macos/VIPModelGroup/Tools",
    "tests",
    "experiments/persistent_local_index/tests",
)
VALID_TEST_PATH_PREFIXES = tuple(f"{root}/" for root in ACTIVE_TEST_ROOTS)


def is_valid_test_path(value: Any) -> bool:
    return (
        isinstance(value, str)
        and has_prefix(value, VALID_TEST_PATH_PREFIXES)
        and value.endswith(".py")
    )


def check_header(payload: dict[str, Any], errors: list[str]) -> None:
    if payload.get("schema_version") != 1:
        errors.append(f"unsupported schema_version: {payload.get('schema_version')!r} (expected 1)")
    missing_keys = [key for key in REQUIRED_TOP_LEVEL_KEYS if key not in payload]
    errors.extend(f"missing required top-level key: {key}" for key in missing_keys)


def parse_excluded_prefixes(payload: dict[str, Any], errors: list[str]) -> tuple[str, ...]:
    excluded_raw = payload.get("excluded_prefixes")
    if isinstance(excluded_raw, list) and all(is_nonempty_str(item) for item in excluded_raw):
        return tuple(excluded_raw)
    errors.append("excluded_prefixes must be a list of non-empty strings")
    return ("tests/gate3/",)


def _extract_shard_tier(shard_id: str, shard_def: Any, errors: list[str]) -> str | None:
    tier = shard_def.get("tier") if isinstance(shard_def, dict) else None
    if tier in LINUX_SHARD_TIERS:
        return tier
    errors.append(f"shard {shard_id!r} must declare a valid Linux tier in {sorted(LINUX_SHARD_TIERS)}")
    return None


def parse_shards(payload: dict[str, Any], errors: list[str]) -> dict[str, str]:
    shards_raw = payload.get("shards")
    if not isinstance(shards_raw, dict) or not shards_raw:
        errors.append("shards must be a non-empty JSON object mapping shard_id -> definition")
        return {}
    valid_shards: dict[str, str] = {}
    for shard_id, shard_def in shards_raw.items():
        tier = _extract_shard_tier(shard_id, shard_def, errors)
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


DEFAULT_LOCKFILE_REL = "requirements/ci-synthetic.lock"
_LOCKFILE_PIN_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*[A-Za-z0-9]")
# The audit job runs before dependency installation. Model the workflow targets,
# independently of the host running the audit or a manifest-supplied override.
_LINUX_PYTHONS = frozenset({(3, 11), (3, 14)})
_LINUX_MARKERS = {
    "sys_platform": "linux",
    "platform_system": "Linux",
    "platform_python_implementation": "CPython",
    "implementation_name": "cpython",
}
_MARKER_OPS = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
_MISSING_PACKAGE_PATTERNS = (
    re.compile(
        r"\b(?:missing|lacks|without)\s+"
        r"(?:optional\s+)?(?:package|module|dependency)?\s*"
        r"['\"`]([A-Za-z0-9][A-Za-z0-9._-]*)['\"`]",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:package|module|dependency)\s+"
        r"['\"`]([A-Za-z0-9][A-Za-z0-9._-]*)['\"`]\s+"
        r"(?:is\s+)?(?:missing|unavailable|absent|not\s+installed|outside\b)",
        re.IGNORECASE,
    ),
)


def _normalize_package_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _clause_versions(clause: str) -> frozenset[tuple[int, int]]:
    """Evaluate the lock generator's marker subset with no optional imports."""
    match = re.fullmatch(r"(\w+)\s*(==|!=|<=|>=|<|>)\s*(['\"])([\w.]+)\3", clause)
    if not match:
        raise ValueError(f"unsupported lock marker: {clause!r}")
    field, op, _, value = match.groups()
    compare = _MARKER_OPS[op]
    if field in _LINUX_MARKERS and op in {"==", "!="}:
        return _LINUX_PYTHONS if compare(_LINUX_MARKERS[field], value) else frozenset()
    # The workflow fixes only the minor version. Full-version bounds must
    # apply identically to every patch release of that minor.
    boundary = re.fullmatch(r"(\d+)\.(\d+)(?:\.0)?", value)
    if boundary and (field == "python_version" or (field == "python_full_version" and op in {"<", ">="})):
        target = tuple(map(int, boundary.groups()))
        return frozenset(v for v in _LINUX_PYTHONS if compare(v, target))
    raise ValueError(f"unsupported lock marker: {clause!r}")


def _pin_versions(line: str) -> frozenset[tuple[int, int]]:
    _, separator, marker = line.partition("#")[0].rstrip(" \t\\").partition(";")
    versions = _LINUX_PYTHONS
    if separator:
        for clause in re.split(r"\s+and\s+", marker.strip()):
            versions &= _clause_versions(clause)
    return versions


def _linux_pins(lines: list[str], errors: list[str]) -> frozenset[str]:
    coverage: dict[str, set[tuple[int, int]]] = {}
    for number, line in enumerate(lines, 1):
        if not (match := _LOCKFILE_PIN_RE.match(line)):
            continue
        try:
            versions = _pin_versions(line)
        except ValueError as exc:
            errors.append(f"{DEFAULT_LOCKFILE_REL}:{number}: {exc}")
            continue
        coverage.setdefault(_normalize_package_name(match.group(1)), set()).update(versions)
    return frozenset(name for name, versions in coverage.items() if versions == _LINUX_PYTHONS)


def parse_lockfile_packages(
    repo_root: Path,
    payload: dict[str, Any],
    errors: list[str],
) -> frozenset[str]:
    """Check the lockfile installed by CI, without following manifest-supplied paths."""
    policy = payload.get("dependency_policy", {})
    if not isinstance(policy, dict) or policy.get("python_lockfile", DEFAULT_LOCKFILE_REL) != DEFAULT_LOCKFILE_REL:
        errors.append(f"dependency_policy.python_lockfile must match {DEFAULT_LOCKFILE_REL}")
        return frozenset()
    lockfile = repo_root / DEFAULT_LOCKFILE_REL
    try:
        lines = lockfile.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        errors.append(f"cannot read {DEFAULT_LOCKFILE_REL}: {exc}")
        return frozenset()
    packages = _linux_pins(lines, errors)
    if not packages:
        errors.append(f"no package pins cover all Linux Python versions in {DEFAULT_LOCKFILE_REL}")
    return packages


def _extract_claimed_missing_packages(rationale: str) -> list[str]:
    return sorted({match.group(1) for pattern in _MISSING_PACKAGE_PATTERNS for match in pattern.finditer(rationale)})


def _validate_non_linux_entry(
    entry: dict[str, Any],
    errors: list[str],
    pinned_packages: frozenset[str],
) -> None:
    test_path = entry["test_path"]
    tier = entry["tier"]
    if entry.get("shard") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must have shard=null (got {entry.get('shard')!r})")
    if entry.get("workflow") is not None:
        errors.append(f"{test_path}: non-Linux tier {tier!r} must not declare workflow")
    rationale = entry.get("rationale")
    if not is_nonempty_str(rationale):
        errors.append(f"{test_path}: non-Linux tier {tier!r} requires a non-empty rationale")
        return
    if tier == "manual-qualification" and pinned_packages:
        for pkg in _extract_claimed_missing_packages(rationale):
            if _normalize_package_name(pkg) in pinned_packages:
                errors.append(
                    f"{test_path}: manual-qualification rationale claims package {pkg!r} is missing, "
                    f"but it is already pinned in {DEFAULT_LOCKFILE_REL}"
                )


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
        _validate_non_linux_entry(entry, errors, context["pinned_packages"])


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

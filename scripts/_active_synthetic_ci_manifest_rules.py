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


REQUIRED_TEST_ROOTS: tuple[str, ...] = (
    "tests",
    "experiments/persistent_local_index/tests",
)
VALID_TEST_PATH_PREFIXES = tuple(f"{root}/" for root in REQUIRED_TEST_ROOTS)


def is_valid_test_path(value: Any) -> bool:
    return isinstance(value, str) and has_prefix(value, VALID_TEST_PATH_PREFIXES) and value.endswith(".py")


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


OUTCOME_SCHEMA_VERSION = 2
COLLECTION_OUTCOME_KEYS = (
    "collection_errors",
    "collection_skipped",
    "collection_xfailed",
)
TERMINAL_ITEM_OUTCOME_KEYS = (
    "passed",
    "skipped",
    "xfailed",
    "xpassed",
    "failed",
    "setup_errors",
    "not_run",
    "deselected",
)
ITEM_PHASE_ANNOTATION_KEYS = ("teardown_errors",)
REQUIRED_OUTCOME_INT_KEYS = (
    "collected",
    *TERMINAL_ITEM_OUTCOME_KEYS,
    *ITEM_PHASE_ANNOTATION_KEYS,
    "pytest_exit_code",
)


def _is_nonneg_int(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, int) and value >= 0


def _validate_unique_str_list(value: Any, field_name: str, errors: list[str]) -> list[str] | None:
    if not isinstance(value, list) or not all(is_nonempty_str(item) for item in value):
        errors.append(f"outcome {field_name} must be a list of non-empty strings")
        return None
    if len(set(value)) != len(value):
        errors.append(f"outcome {field_name} contains duplicate module entries")
        return None
    return value


def _check_selected_modules(
    coverage: dict[str, Any],
    expected_shard: str,
    expected_modules: list[str],
    errors: list[str],
) -> None:
    if coverage.get("shard_id") != expected_shard:
        errors.append(f"outcome shard_id mismatch: {coverage.get('shard_id')!r} != {expected_shard!r}")
    selected = _validate_unique_str_list(coverage.get("selected_modules"), "module_coverage.selected_modules", errors)
    if selected is not None and set(selected) != set(expected_modules):
        errors.append("outcome module_coverage.selected_modules does not match resolved shard list")
    count = coverage.get("selected_module_count")
    if not _is_nonneg_int(count) or count != len(expected_modules):
        errors.append("outcome module_coverage.selected_module_count mismatch")


def _check_collected_module_count(
    coverage: dict[str, Any],
    collected_mods: list[str] | None,
    errors: list[str],
) -> None:
    col_count = coverage.get("collected_module_count")
    if not _is_nonneg_int(col_count):
        errors.append("outcome module_coverage.collected_module_count must be a non-negative integer")
        return
    if collected_mods is not None and col_count != len(collected_mods):
        errors.append("outcome module_coverage.collected_module_count mismatch")


def _check_derived_omissions(
    expected_set: set[str],
    observed_set: set[str],
    omitted: list[str] | None,
    errors: list[str],
) -> None:
    unexpected = sorted(observed_set - expected_set)
    if unexpected:
        errors.append(f"unexpected observed modules not in selected shard: {', '.join(unexpected)}")
    derived_omitted = sorted(expected_set - observed_set)
    if omitted is not None and sorted(omitted) != derived_omitted:
        errors.append(
            f"outcome module_coverage.omitted_modules ({sorted(omitted)}) disagrees with derived omissions ({derived_omitted})"
        )
    if derived_omitted:
        errors.append(f"selected shard modules omitted from pytest execution: {', '.join(derived_omitted)}")


def _check_observed_modules(
    coverage: dict[str, Any],
    expected_set: set[str],
    errors: list[str],
) -> tuple[int, int] | None:
    collected_mods = _validate_unique_str_list(
        coverage.get("collected_modules"), "module_coverage.collected_modules", errors
    )
    reported_mods = _validate_unique_str_list(
        coverage.get("reported_modules"), "module_coverage.reported_modules", errors
    )
    omitted_mods = _validate_unique_str_list(
        coverage.get("omitted_modules"), "module_coverage.omitted_modules", errors
    )
    _check_collected_module_count(coverage, collected_mods, errors)
    if collected_mods is None or reported_mods is None:
        return None
    _check_derived_omissions(expected_set, set(collected_mods) | set(reported_mods), omitted_mods, errors)
    return len(collected_mods), len(reported_mods)


def _validate_module_coverage(
    coverage: Any,
    expected_shard: str,
    expected_modules: list[str],
    errors: list[str],
) -> tuple[int, int] | None:
    if not isinstance(coverage, dict):
        errors.append("outcome accounting missing object: module_coverage")
        return None
    _check_selected_modules(coverage, expected_shard, expected_modules, errors)
    return _check_observed_modules(coverage, set(expected_modules), errors)


def _validate_nonneg_int_keys(
    obj: dict[str, Any],
    section: str,
    keys: tuple[str, ...],
    errors: list[str],
) -> bool:
    invalid = [key for key in keys if not _is_nonneg_int(obj.get(key))]
    errors.extend(f"outcome {section}.{key} must be a non-negative integer" for key in invalid)
    return not invalid


def _validate_collection_outcomes(
    collection: Any,
    reported_mod_count: int | None,
    expected_exit_code: int,
    errors: list[str],
) -> None:
    if not isinstance(collection, dict):
        errors.append("outcome accounting missing object: collection_outcomes")
        return
    if not _validate_nonneg_int_keys(collection, "collection_outcomes", COLLECTION_OUTCOME_KEYS, errors):
        return
    total_events = sum(collection[key] for key in COLLECTION_OUTCOME_KEYS)
    if reported_mod_count is not None and reported_mod_count > total_events:
        errors.append(
            f"module_coverage.reported_modules count ({reported_mod_count}) exceeds collection events ({total_events})"
        )
    if expected_exit_code == 0 and collection["collection_errors"] > 0:
        errors.append("contradictory successful record: pytest exited 0 with non-zero collection_errors")


def _validate_item_conservation(outcomes: dict[str, Any], errors: list[str]) -> None:
    terminal_total = sum(outcomes[key] for key in TERMINAL_ITEM_OUTCOME_KEYS)
    if terminal_total != outcomes["collected"]:
        errors.append(
            f"item outcome conservation violation: terminal outcomes sum ({terminal_total}) != collected ({outcomes['collected']})"
        )
    executed_items = max(outcomes["collected"] - outcomes["deselected"] - outcomes["not_run"], 0)
    if outcomes["teardown_errors"] > executed_items:
        errors.append(
            f"outcome teardown_errors ({outcomes['teardown_errors']}) exceeds executed items ({executed_items})"
        )


def _validate_item_module_consistency(
    outcomes: dict[str, Any],
    collected_mod_count: int | None,
    errors: list[str],
) -> None:
    if collected_mod_count is None:
        return
    scheduled_items = outcomes["collected"] - outcomes["deselected"]
    if scheduled_items < collected_mod_count:
        errors.append(
            f"inconsistent item/module totals: scheduled items ({scheduled_items}) < collected modules ({collected_mod_count})"
        )
    if scheduled_items > 0 and collected_mod_count == 0:
        errors.append(
            f"inconsistent item/module totals: {scheduled_items} scheduled item(s) with zero collected modules"
        )


def _validate_success_invariants(outcomes: dict[str, Any], errors: list[str]) -> None:
    if outcomes["collected"] == 0:
        errors.append("pytest exited 0 with zero collected test cases")
    for key in ("failed", "setup_errors", "teardown_errors", "not_run"):
        if outcomes[key] > 0:
            errors.append(f"contradictory successful record: pytest exited 0 with non-zero {key} ({outcomes[key]})")


def _validate_outcome_invariants(
    outcomes: dict[str, Any],
    collected_mod_count: int | None,
    expected_exit_code: int,
    errors: list[str],
) -> None:
    _validate_item_conservation(outcomes, errors)
    if outcomes["pytest_exit_code"] != expected_exit_code:
        errors.append(
            f"outcome pytest_exit_code ({outcomes['pytest_exit_code']}) != observed exit code ({expected_exit_code})"
        )
    if outcomes["deselected"] > 0:
        errors.append(f"unexpected pytest deselection: {outcomes['deselected']} test case(s) deselected")
    _validate_item_module_consistency(outcomes, collected_mod_count, errors)
    if expected_exit_code == 0:
        _validate_success_invariants(outcomes, errors)


def validate_outcome_record(
    record: Any,
    expected_shard: str,
    expected_modules: list[str],
    expected_exit_code: int,
) -> list[str]:
    """Validate a machine-readable pytest outcome record fail-closed."""
    if not isinstance(record, dict):
        return ["outcome accounting root must be a JSON object"]
    errors: list[str] = []
    if record.get("schema_version") != OUTCOME_SCHEMA_VERSION:
        errors.append(f"unsupported outcome schema_version: {record.get('schema_version')!r}")
    mod_counts = _validate_module_coverage(record.get("module_coverage"), expected_shard, expected_modules, errors)
    collected_mod_count, reported_mod_count = mod_counts if mod_counts is not None else (None, None)
    _validate_collection_outcomes(record.get("collection_outcomes"), reported_mod_count, expected_exit_code, errors)
    outcomes = record.get("test_outcomes")
    if not isinstance(outcomes, dict):
        errors.append("outcome accounting missing object: test_outcomes")
    elif _validate_nonneg_int_keys(outcomes, "test_outcomes", REQUIRED_OUTCOME_INT_KEYS, errors):
        _validate_outcome_invariants(outcomes, collected_mod_count, expected_exit_code, errors)
    return errors

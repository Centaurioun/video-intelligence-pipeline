"""Low-complexity manifest validation helpers for personal_library_generation."""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re
from typing import Any, Callable

from gate0.canonical_json import canonical_bytes
from ._personal_library_streaming import validate_manifest_size


_MANIFEST_SCHEMA = "vip.personal-local.library-generation-manifest.v1"
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_MANIFEST_FIELDS = frozenset({
    "schema_id", "generation_id", "library_id", "inventory_id",
    "inventory_revision_id", "inventory_sha256", "inventory_state",
    "coverage_state", "included_occurrence_ids", "excluded_occurrences",
    "artifacts",
})
_EXCLUSION_FIELDS = frozenset({"occurrence_id", "reason_code"})
_ARTIFACT_FIELDS = frozenset({"artifact_id", "kind", "relative_path", "sha256", "byte_count"})
_UNCERTAIN_INVENTORY_CODES = frozenset({
    "DIRECTORY_UNAVAILABLE", "SOURCE_UNAVAILABLE", "SOURCE_REVISION_CHANGED",
})
_HEADER_ID_FIELDS = ("generation_id", "library_id", "inventory_id", "inventory_revision_id")


def _identifier(value: object, code: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(code)
    if len(value.encode("utf-8")) > 256 or any(ord(ch) < 0x20 for ch in value):
        raise ValueError(code)
    return value


def _digest(value: object, code: str) -> str:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise ValueError(code)
    return value


def _closed(value: object, fields: frozenset[str], code: str) -> dict[str, Any]:
    if type(value) is not dict or frozenset(value) != fields:
        raise ValueError(code)
    return value


def _decode_manifest_json(raw: bytes) -> object:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_JSON_INVALID") from exc


def parse_manifest_envelope(
    raw: bytes,
    expected_sha256: str,
    max_bytes: int | None,
) -> tuple[dict[str, Any], str]:
    validate_manifest_size(raw, max_bytes)
    expected = _digest(expected_sha256, "LIBRARY_GENERATION_MANIFEST_DIGEST_INVALID")
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_DIGEST_MISMATCH")
    item = _closed(_decode_manifest_json(raw), _MANIFEST_FIELDS, "LIBRARY_GENERATION_MANIFEST_FIELDS_INVALID")
    if canonical_bytes(item) != raw or item["schema_id"] != _MANIFEST_SCHEMA:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_CANONICAL_OR_SCHEMA_INVALID")
    return item, actual


def validate_manifest_identifiers(item: dict[str, Any]) -> None:
    for field in _HEADER_ID_FIELDS:
        _identifier(item[field], "LIBRARY_GENERATION_" + field.upper() + "_INVALID")


def _assert_inventory_snapshot_verified(inventory: object) -> None:
    from .personal_library_inventory import InventorySnapshot
    if type(inventory) is not InventorySnapshot:
        raise ValueError("LIBRARY_GENERATION_VERIFIED_INVENTORY_REQUIRED")
    if any(issue.code in _UNCERTAIN_INVENTORY_CODES for issue in inventory.issues):
        raise ValueError("LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")


def _assert_inventory_verified(item: dict[str, Any], inventory: object) -> None:
    if item["inventory_state"] != "VERIFIED":
        raise ValueError("LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")
    _assert_inventory_snapshot_verified(inventory)


def validate_manifest_inventory(
    item: dict[str, Any],
    inventory: Any,
    actual_inventory_sha: str,
) -> str:
    expected = (inventory.library_id, inventory.library_id, actual_inventory_sha, actual_inventory_sha)
    observed = (
        item["library_id"],
        item["inventory_id"],
        item["inventory_revision_id"],
        item["inventory_sha256"],
    )
    if observed != expected:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_CONTENT_MISMATCH")
    _assert_inventory_verified(item, inventory)
    state = item["coverage_state"]
    if type(state) is not str or state not in {"COMPLETE", "PARTIAL"}:
        raise ValueError("LIBRARY_GENERATION_COVERAGE_STATE_INVALID")
    return state


def _parse_included_ids(included_raw: list[object]) -> tuple[str, ...]:
    included = tuple(
        _identifier(value, "LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
        for value in included_raw
    )
    if len(set(included)) != len(included):
        raise ValueError("LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
    return included


def _parse_single_exclusion(raw_exclusion: object) -> tuple[str, str]:
    exclusion = _closed(raw_exclusion, _EXCLUSION_FIELDS, "LIBRARY_GENERATION_EXCLUSION_FIELDS_INVALID")
    occurrence = _identifier(exclusion["occurrence_id"], "LIBRARY_GENERATION_EXCLUSION_ID_INVALID")
    reason = _identifier(exclusion["reason_code"], "LIBRARY_GENERATION_EXCLUSION_REASON_INVALID")
    return occurrence, reason


def _assert_no_overlap(
    included: tuple[str, ...],
    excluded: tuple[tuple[str, str], ...],
) -> None:
    excluded_ids = [occurrence for occurrence, _ in excluded]
    if len(set(excluded_ids)) != len(excluded_ids):
        raise ValueError("LIBRARY_GENERATION_OCCURRENCE_COVERAGE_OVERLAP")
    if set(included).intersection(excluded_ids):
        raise ValueError("LIBRARY_GENERATION_OCCURRENCE_COVERAGE_OVERLAP")


def _assert_coverage_state(
    state: str,
    included: tuple[str, ...],
    excluded: tuple[tuple[str, str], ...],
) -> None:
    _assert_no_overlap(included, excluded)
    if state == "COMPLETE" and excluded:
        raise ValueError("LIBRARY_GENERATION_COMPLETE_HAS_EXCLUSIONS")
    if state == "PARTIAL" and not excluded:
        raise ValueError("LIBRARY_GENERATION_PARTIAL_EXCLUSIONS_REQUIRED")


def _issue_reason_map(
    inventory: Any,
    issue_id_fn: Callable[[object, object], str],
) -> dict[str, str]:
    return {issue_id_fn(inventory, issue): issue.code for issue in inventory.issues}


def _assert_issue_exclusions(
    included: set[str],
    excluded: tuple[tuple[str, str], ...],
    issue_reason: dict[str, str],
) -> None:
    if included.intersection(issue_reason):
        raise ValueError("LIBRARY_GENERATION_ISSUE_MUST_BE_EXCLUDED")
    if any(issue_reason.get(occurrence, reason) != reason for occurrence, reason in excluded):
        raise ValueError("LIBRARY_GENERATION_ISSUE_REASON_MISMATCH")


def _assert_inventory_coverage_match(
    inventory: Any,
    included: tuple[str, ...],
    excluded: tuple[tuple[str, str], ...],
    issue_reason: dict[str, str],
) -> None:
    expected_ids = {entry.occurrence_id for entry in inventory.entries}.union(issue_reason)
    observed_ids = set(included).union(occurrence for occurrence, _ in excluded)
    if observed_ids != expected_ids:
        raise ValueError("LIBRARY_GENERATION_COVERAGE_INVENTORY_MISMATCH")
    _assert_issue_exclusions(set(included), excluded, issue_reason)


def validate_manifest_coverage(
    item: dict[str, Any],
    inventory: Any,
    state: str,
    issue_id_fn: Callable[[object, object], str],
) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    included_raw, excluded_raw = item["included_occurrence_ids"], item["excluded_occurrences"]
    if type(included_raw) is not list or type(excluded_raw) is not list:
        raise ValueError("LIBRARY_GENERATION_COVERAGE_INVALID")
    included = _parse_included_ids(included_raw)
    excluded = tuple(_parse_single_exclusion(raw_ex) for raw_ex in excluded_raw)
    _assert_coverage_state(state, included, excluded)
    issue_reason = _issue_reason_map(inventory, issue_id_fn)
    _assert_inventory_coverage_match(inventory, included, excluded, issue_reason)
    if state == "COMPLETE" and inventory.issues:
        raise ValueError("LIBRARY_GENERATION_COMPLETE_HAS_INVENTORY_ISSUES")
    return included, excluded


def _has_invalid_path_parts(path: str) -> bool:
    if "\\" in path or PurePosixPath(path).is_absolute():
        return True
    return any(part in {"", ".", ".."} for part in path.split("/"))


def _validate_artifact_path(path: object) -> str:
    if type(path) is not str or not path:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    if _has_invalid_path_parts(path):
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    return path


def _parse_single_artifact(raw_artifact: object, ref_cls: Any) -> Any:
    artifact = _closed(raw_artifact, _ARTIFACT_FIELDS, "LIBRARY_GENERATION_ARTIFACT_FIELDS_INVALID")
    artifact_id = _identifier(artifact["artifact_id"], "LIBRARY_GENERATION_ARTIFACT_ID_INVALID")
    kind = _identifier(artifact["kind"], "LIBRARY_GENERATION_ARTIFACT_KIND_INVALID")
    path = _validate_artifact_path(artifact["relative_path"])
    digest = _digest(artifact["sha256"], "LIBRARY_GENERATION_ARTIFACT_DIGEST_INVALID")
    size = artifact["byte_count"]
    if type(size) is not int or size <= 0:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_INVALID")
    return ref_cls(artifact_id, kind, path, digest, size)


def _record_unique_artifact(
    ref: Any,
    artifact_ids: set[str],
    paths: set[str],
) -> Any:
    if ref.artifact_id in artifact_ids or ref.relative_path in paths:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_DUPLICATE")
    artifact_ids.add(ref.artifact_id)
    paths.add(ref.relative_path)
    return ref


def validate_manifest_artifacts(artifacts_raw: object, ref_cls: Any) -> tuple[Any, ...]:
    if type(artifacts_raw) is not list or not artifacts_raw:
        raise ValueError("LIBRARY_GENERATION_ARTIFACTS_REQUIRED")
    artifact_ids: set[str] = set()
    paths: set[str] = set()
    return tuple(
        _record_unique_artifact(_parse_single_artifact(raw_artifact, ref_cls), artifact_ids, paths)
        for raw_artifact in artifacts_raw
    )

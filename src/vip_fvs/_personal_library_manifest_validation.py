"""Low-complexity manifest validation helpers for personal_library_generation."""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re
from typing import Any, Callable

from gate0.canonical_json import canonical_bytes
from ._personal_library_streaming import validate_manifest_size, validate_positive_bound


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


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _identifier(value: object, code: str) -> str:
    _require(type(value) is str, code)
    _require(bool(value), code)
    _require(len(value.encode("utf-8")) <= 256, code)
    _require(min(value) >= " ", code)
    return value


def _digest(value: object, code: str) -> str:
    _require(type(value) is str, code)
    _require(_DIGEST.fullmatch(value) is not None, code)
    return value


def _closed(value: object, fields: frozenset[str], code: str) -> dict[str, Any]:
    _require(type(value) is dict, code)
    _require(frozenset(value) == fields, code)
    return value


def _decode_manifest_json(raw: bytes) -> object:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_JSON_INVALID") from exc


def _stream_canonical_list(hasher: Any, items: list[Any]) -> int:
    hasher.update(b"[")
    total = 1
    for index, element in enumerate(items):
        if index > 0:
            hasher.update(b",")
            total += 1
        encoded = canonical_bytes(element)
        hasher.update(encoded)
        total += len(encoded)
    hasher.update(b"]")
    return total + 1


def _stream_canonical_field(hasher: Any, key: str, value: Any, first: bool) -> int:
    prefix = (b"" if first else b",") + canonical_bytes(key) + b":"
    hasher.update(prefix)
    if type(value) is list:
        return len(prefix) + _stream_canonical_list(hasher, value)
    encoded = canonical_bytes(value)
    hasher.update(encoded)
    return len(prefix) + len(encoded)


def stream_manifest_canonical_digest(item: dict[str, Any]) -> tuple[str, int]:
    """Compute canonical JSON SHA-256 and byte length incrementally without full-copy buffering."""
    hasher = hashlib.sha256()
    hasher.update(b"{")
    total = 1
    for index, key in enumerate(sorted(item)):
        total += _stream_canonical_field(hasher, key, item[key], index == 0)
    hasher.update(b"}")
    return hasher.hexdigest(), total + 1


def parse_manifest_envelope(
    raw: bytes | dict[str, Any],
    expected_sha256: str,
    max_bytes: int | None,
) -> tuple[dict[str, Any], str]:
    expected = _digest(expected_sha256, "LIBRARY_GENERATION_MANIFEST_DIGEST_INVALID")
    if type(raw) is dict:
        item = _closed(raw, _MANIFEST_FIELDS, "LIBRARY_GENERATION_MANIFEST_FIELDS_INVALID")
        actual, streamed_len = stream_manifest_canonical_digest(item)
        if max_bytes is not None:
            bound = validate_positive_bound(max_bytes, "LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
            _require(0 < streamed_len <= bound, "LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
        _require(actual == expected, "LIBRARY_GENERATION_MANIFEST_DIGEST_MISMATCH")
        _require(item["schema_id"] == _MANIFEST_SCHEMA, "LIBRARY_GENERATION_MANIFEST_CANONICAL_OR_SCHEMA_INVALID")
        return item, actual
    validate_manifest_size(raw, max_bytes)
    actual = hashlib.sha256(raw).hexdigest()
    _require(actual == expected, "LIBRARY_GENERATION_MANIFEST_DIGEST_MISMATCH")
    item = _closed(_decode_manifest_json(raw), _MANIFEST_FIELDS, "LIBRARY_GENERATION_MANIFEST_FIELDS_INVALID")
    streamed_sha, streamed_len = stream_manifest_canonical_digest(item)
    _require(
        streamed_len == len(raw) and streamed_sha == actual,
        "LIBRARY_GENERATION_MANIFEST_CANONICAL_OR_SCHEMA_INVALID",
    )
    _require(item["schema_id"] == _MANIFEST_SCHEMA, "LIBRARY_GENERATION_MANIFEST_CANONICAL_OR_SCHEMA_INVALID")
    return item, actual


def validate_manifest_identifiers(item: dict[str, Any]) -> None:
    for field in _HEADER_ID_FIELDS:
        _identifier(item[field], "LIBRARY_GENERATION_" + field.upper() + "_INVALID")


def _assert_inventory_snapshot_verified(inventory: object) -> None:
    from .personal_library_inventory import InventorySnapshot
    _require(type(inventory) is InventorySnapshot, "LIBRARY_GENERATION_VERIFIED_INVENTORY_REQUIRED")
    issue_codes = {issue.code for issue in inventory.issues}
    _require(issue_codes.isdisjoint(_UNCERTAIN_INVENTORY_CODES), "LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")


def _assert_inventory_verified(item: dict[str, Any], inventory: object) -> None:
    _require(item["inventory_state"] == "VERIFIED", "LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")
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
    _require(observed == expected, "LIBRARY_GENERATION_INVENTORY_CONTENT_MISMATCH")
    _assert_inventory_verified(item, inventory)
    state = item["coverage_state"]
    _require(type(state) is str, "LIBRARY_GENERATION_COVERAGE_STATE_INVALID")
    _require(state in {"COMPLETE", "PARTIAL"}, "LIBRARY_GENERATION_COVERAGE_STATE_INVALID")
    return state


def _parse_included_ids(included_raw: list[object]) -> tuple[str, ...]:
    included = tuple(
        _identifier(value, "LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
        for value in included_raw
    )
    _require(len(set(included)) == len(included), "LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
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
    _require(len(set(excluded_ids)) == len(excluded_ids), "LIBRARY_GENERATION_OCCURRENCE_COVERAGE_OVERLAP")
    _require(set(included).isdisjoint(excluded_ids), "LIBRARY_GENERATION_OCCURRENCE_COVERAGE_OVERLAP")


def _assert_coverage_state(
    state: str,
    included: tuple[str, ...],
    excluded: tuple[tuple[str, str], ...],
) -> None:
    _assert_no_overlap(included, excluded)
    if state == "COMPLETE":
        _require(not excluded, "LIBRARY_GENERATION_COMPLETE_HAS_EXCLUSIONS")
        return
    _require(bool(excluded), "LIBRARY_GENERATION_PARTIAL_EXCLUSIONS_REQUIRED")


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
    _require(included.isdisjoint(issue_reason), "LIBRARY_GENERATION_ISSUE_MUST_BE_EXCLUDED")
    mismatched = any(issue_reason.get(occ, reason) != reason for occ, reason in excluded)
    _require(not mismatched, "LIBRARY_GENERATION_ISSUE_REASON_MISMATCH")


def _assert_inventory_coverage_match(
    inventory: Any,
    included: tuple[str, ...],
    excluded: tuple[tuple[str, str], ...],
    issue_reason: dict[str, str],
) -> None:
    expected_ids = {entry.occurrence_id for entry in inventory.entries}.union(issue_reason)
    observed_ids = set(included).union(dict(excluded))
    _require(observed_ids == expected_ids, "LIBRARY_GENERATION_COVERAGE_INVENTORY_MISMATCH")
    _assert_issue_exclusions(set(included), excluded, issue_reason)


def validate_manifest_coverage(
    item: dict[str, Any],
    inventory: Any,
    state: str,
    issue_id_fn: Callable[[object, object], str],
) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    included_raw, excluded_raw = item["included_occurrence_ids"], item["excluded_occurrences"]
    _require(type(included_raw) is list, "LIBRARY_GENERATION_COVERAGE_INVALID")
    _require(type(excluded_raw) is list, "LIBRARY_GENERATION_COVERAGE_INVALID")
    included = _parse_included_ids(included_raw)
    excluded = tuple(map(_parse_single_exclusion, excluded_raw))
    _assert_coverage_state(state, included, excluded)
    issue_reason = _issue_reason_map(inventory, issue_id_fn)
    _assert_inventory_coverage_match(inventory, included, excluded, issue_reason)
    if state == "COMPLETE":
        _require(not inventory.issues, "LIBRARY_GENERATION_COMPLETE_HAS_INVENTORY_ISSUES")
    return included, excluded


def _validate_artifact_path(path: object) -> str:
    _require(type(path) is str, "LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    _require(bool(path), "LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    _require("\\" not in path, "LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    _require(not PurePosixPath(path).is_absolute(), "LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    _require(set(path.split("/")).isdisjoint({"", ".", ".."}), "LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    return path


def _parse_single_artifact(raw_artifact: object, ref_cls: Any) -> Any:
    artifact = _closed(raw_artifact, _ARTIFACT_FIELDS, "LIBRARY_GENERATION_ARTIFACT_FIELDS_INVALID")
    artifact_id = _identifier(artifact["artifact_id"], "LIBRARY_GENERATION_ARTIFACT_ID_INVALID")
    kind = _identifier(artifact["kind"], "LIBRARY_GENERATION_ARTIFACT_KIND_INVALID")
    path = _validate_artifact_path(artifact["relative_path"])
    digest = _digest(artifact["sha256"], "LIBRARY_GENERATION_ARTIFACT_DIGEST_INVALID")
    size = artifact["byte_count"]
    _require(type(size) is int, "LIBRARY_GENERATION_ARTIFACT_SIZE_INVALID")
    _require(size > 0, "LIBRARY_GENERATION_ARTIFACT_SIZE_INVALID")
    return ref_cls(artifact_id, kind, path, digest, size)


def _record_unique_artifact(
    ref: Any,
    artifact_ids: set[str],
    paths: set[str],
) -> Any:
    _require(ref.artifact_id not in artifact_ids, "LIBRARY_GENERATION_ARTIFACT_DUPLICATE")
    _require(ref.relative_path not in paths, "LIBRARY_GENERATION_ARTIFACT_DUPLICATE")
    artifact_ids.add(ref.artifact_id)
    paths.add(ref.relative_path)
    return ref


def validate_manifest_artifacts(artifacts_raw: object, ref_cls: Any) -> tuple[Any, ...]:
    _require(type(artifacts_raw) is list, "LIBRARY_GENERATION_ARTIFACTS_REQUIRED")
    _require(bool(artifacts_raw), "LIBRARY_GENERATION_ARTIFACTS_REQUIRED")
    artifact_ids: set[str] = set()
    paths: set[str] = set()
    return tuple(
        _record_unique_artifact(_parse_single_artifact(raw_artifact, ref_cls), artifact_ids, paths)
        for raw_artifact in artifacts_raw
    )


def _should_use_sidecar_manifest(
    manifest_len: int,
    max_manifest_bytes: int | None,
    allow_sidecar_manifest: bool,
) -> bool:
    if not allow_sidecar_manifest:
        return False
    if max_manifest_bytes is None:
        return True
    return manifest_len > max_manifest_bytes


def validate_built_manifest(
    manifest_dict: dict[str, Any],
    snapshot: Any,
    options: tuple[int | None, bool],
    validator: Callable[..., Any],
) -> Any:
    """Validate a newly constructed manifest dict using streaming digest verification."""
    max_manifest_bytes, allow_sidecar_manifest = options
    manifest_sha, manifest_len = stream_manifest_canonical_digest(manifest_dict)
    if _should_use_sidecar_manifest(manifest_len, max_manifest_bytes, allow_sidecar_manifest):
        return validator(
            manifest_dict, expected_sha256=manifest_sha, inventory=snapshot, max_bytes=None
        )
    if max_manifest_bytes is not None and manifest_len > max_manifest_bytes:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    raw = canonical_bytes(manifest_dict)
    return validator(
        raw, expected_sha256=manifest_sha, inventory=snapshot, max_bytes=max_manifest_bytes
    )

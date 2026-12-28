"""Private phase, preflight, and disposition helpers for `vip_fvs.multi_source_lifecycle`."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SUCCESS_INDEX_DISPOSITIONS = frozenset({
    "INDEXED",
    "SKIPPED_UNCHANGED",
    "REUSED_DUPLICATE",
})
_TERMINAL_FAILURE_DISPOSITIONS = frozenset({"FAILED", "REFUSED"})
_COMPLETE_RECONCILE_DISPOSITIONS = frozenset({
    "INDEXED",
    "SKIPPED_UNCHANGED",
    "REUSED_DUPLICATE",
    "UNCHANGED",
    "REMOVED",
    "ALREADY_ABSENT",
})


@dataclass(frozen=True)
class PreflightConfig:
    attestations: Sequence[Mapping[str, Any]] | None
    authorizations: Sequence[Mapping[str, Any]] | None
    authorize_source: Callable[[Any], bool] | None
    output_root: str | Path | None


def plan_digest(plan: Any) -> str:
    plan_body = [
        {
            "locator": op.locator,
            "kind": op.kind,
            "old_revision": getattr(op.previous_entry, "revision_id", None),
            "old_digest": getattr(op.previous_entry, "source_sha256", None),
            "new_revision": getattr(op.current_entry, "revision_id", None),
            "new_digest": getattr(op.current_entry, "source_sha256", None),
        }
        for op in plan.operations
    ]
    encoded = json.dumps(plan_body, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _require_preflight_context(config: PreflightConfig) -> None:
    if config.authorize_source is None or config.output_root is None:
        from .corpus_admission import CorpusAdmissionError

        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")


def run_reconcile_preflight(plan: Any, current: Any, config: PreflightConfig) -> None:
    _require_preflight_context(config)
    from .multi_source_index import _preflight_batch, _preflight_source_bytes

    schema_version = getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1")
    _preflight_batch(
        current.entries,
        attestations=config.attestations,
        authorizations=config.authorizations,
        operation="multi-source-reconcile",
        output_root=Path(config.output_root),
        manifest_digest=current.manifest_digest,
        plan_digest=plan_digest(plan),
        schema_version=schema_version,
    )
    _preflight_source_bytes(current.entries, config.authorize_source)


def partition_operations(
    operations: Sequence[Any],
) -> tuple[list[Any], list[Any], list[Any]]:
    added_or_changed: list[Any] = []
    unchanged: list[Any] = []
    removals: list[Any] = []
    buckets = {
        "ADDED": added_or_changed,
        "CHANGED": added_or_changed,
        "UNCHANGED": unchanged,
        "REMOVED": removals,
    }
    for op in operations:
        bucket = buckets.get(op.kind)
        if bucket is not None:
            bucket.append(op)
    return added_or_changed, unchanged, removals


def extract_disposition(detail: Any) -> str | None:
    fallback = detail if isinstance(detail, str) else None
    disposition = getattr(detail, "disposition", fallback)
    return disposition if isinstance(disposition, str) else None


def _classify_known_disposition(disposition: str, detail: Any) -> tuple[str, bool]:
    if getattr(detail, "error", None) is not None:
        return "FAILED:INDEX_RESULT_ERROR", False
    return disposition, True


def classify_index_result(detail: Any) -> tuple[str, bool]:
    disposition = extract_disposition(detail)
    if disposition in _TERMINAL_FAILURE_DISPOSITIONS:
        return disposition, False
    if disposition in _SUCCESS_INDEX_DISPOSITIONS:
        return _classify_known_disposition(disposition, detail)
    return "FAILED:UNKNOWN_INDEX_DISPOSITION", False


def _index_single_entry(
    entry: Any,
    index_entry: Callable[[Any], Any],
) -> tuple[str, bool]:
    try:
        return classify_index_result(index_entry(entry))
    except Exception as exc:  # isolate independent operations
        return f"FAILED:{type(exc).__name__}:{exc}", False


def apply_added_or_changed(
    added_or_changed: Sequence[Any],
    index_entry: Callable[[Any], Any],
) -> tuple[dict[str, bool], list[tuple[str, str, str]]]:
    indexed: dict[str, bool] = {}
    outcomes: list[tuple[str, str, str]] = []
    for op in added_or_changed:
        result_disposition, ok = _index_single_entry(op.current_entry, index_entry)
        indexed[op.locator] = ok
        outcomes.append((op.locator, op.kind, result_disposition))
    return indexed, outcomes


def build_replacement_map(added_or_changed: Sequence[Any]) -> dict[str, list[Any]]:
    replacement_by_digest: dict[str, list[Any]] = {}
    for op in added_or_changed:
        if op.current_entry is not None:
            replacement_by_digest.setdefault(op.current_entry.source_sha256, []).append(op)
    return replacement_by_digest


def has_indexed_replacement(
    replacements: Sequence[Any],
    indexed: Mapping[str, bool],
) -> bool:
    return any(indexed.get(repl.locator, False) for repl in replacements)


def _needs_deferred_removal(
    op: Any,
    replacement_by_digest: Mapping[str, Sequence[Any]],
    indexed: Mapping[str, bool],
) -> bool:
    replacements = replacement_by_digest.get(op.previous_entry.source_sha256, ())
    return bool(replacements) and not has_indexed_replacement(replacements, indexed)


def remove_single_location(
    op: Any,
    remove_location: Callable[[str], Any],
) -> tuple[str, str, str]:
    try:
        detail = remove_location(op.locator)
        disposition = "ALREADY_ABSENT" if getattr(detail, "removed", None) is False else "REMOVED"
    except Exception as exc:
        return (op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}")
    return (op.locator, op.kind, disposition)


def apply_removals(
    removals: Sequence[Any],
    replacement_by_digest: Mapping[str, Sequence[Any]],
    indexed: Mapping[str, bool],
    remove_location: Callable[[str], Any],
) -> tuple[list[tuple[str, str, str]], list[str]]:
    outcomes: list[tuple[str, str, str]] = []
    deferred: list[str] = []
    for op in removals:
        if _needs_deferred_removal(op, replacement_by_digest, indexed):
            deferred.append(op.locator)
            outcomes.append((op.locator, op.kind, "DEFERRED_REPLACEMENT_FAILED"))
            continue
        outcomes.append(remove_single_location(op, remove_location))
    return outcomes, deferred


def is_complete_reconciliation(result: Any) -> bool:
    if result.deferred_removals:
        return False
    return all(
        item.disposition in _COMPLETE_RECONCILE_DISPOSITIONS
        for item in result.dispositions
    )

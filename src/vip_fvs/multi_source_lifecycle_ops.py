"""Execution helpers for deterministic multi-source index reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .multi_source_working_window import _CLEAN_RECONCILE_DISPOSITIONS


@dataclass(frozen=True)
class ReconcilePreflight:
    synthetic_attestations: Sequence[Mapping[str, Any]] | None
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None
    authorize_source: Callable[[Any], bool] | None
    output_root: str | Path | None


def _make_disposition(locator: str, kind: str, disposition: str) -> Any:
    from .multi_source_lifecycle import OperationDisposition

    return OperationDisposition(locator, kind, disposition)


def reconcile_plan_digest(plan: Any) -> str:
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


def run_reconcile_preflight(
    plan: Any,
    current: Any,
    preflight: ReconcilePreflight,
) -> None:
    if preflight.authorize_source is None or preflight.output_root is None:
        from .corpus_admission import CorpusAdmissionError

        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import _preflight_batch, _preflight_source_bytes

    _preflight_batch(
        current.entries,
        attestations=preflight.synthetic_attestations,
        authorizations=preflight.synthetic_authorizations,
        operation="multi-source-reconcile",
        output_root=Path(preflight.output_root),
        manifest_digest=current.manifest_digest,
        plan_digest=reconcile_plan_digest(plan),
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )
    _preflight_source_bytes(current.entries, preflight.authorize_source)


def partition_operations(
    plan: Any,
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
    for op in plan.operations:
        bucket = buckets.get(op.kind)
        if bucket is not None:
            bucket.append(op)
    return added_or_changed, unchanged, removals


def apply_add_change_operations(
    operations: Sequence[Any],
    index_entry: Callable[[Any], Any],
) -> tuple[dict[str, bool], list[Any]]:
    indexed: dict[str, bool] = {}
    outcomes: list[Any] = []
    for op in operations:
        try:
            detail = index_entry(op.current_entry)
            disposition = getattr(detail, "disposition", detail if isinstance(detail, str) else "SUCCEEDED")
            indexed[op.locator] = disposition not in {"FAILED", "REFUSED"}
            outcomes.append(_make_disposition(op.locator, op.kind, str(disposition)))
        except Exception as exc:  # isolate independent operations
            indexed[op.locator] = False
            outcomes.append(_make_disposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}"))
    return indexed, outcomes


def replacements_by_digest(
    operations: Sequence[Any],
) -> dict[str, list[Any]]:
    by_digest: dict[str, list[Any]] = {}
    for op in operations:
        if op.current_entry is not None:
            by_digest.setdefault(op.current_entry.source_sha256, []).append(op)
    return by_digest


def apply_single_removal(
    op: Any,
    remove_location: Callable[[str], Any],
) -> Any:
    try:
        detail = remove_location(op.locator)
        removed = getattr(detail, "removed", None)
        disposition = "ALREADY_ABSENT" if removed is False else "REMOVED"
        return _make_disposition(op.locator, op.kind, disposition)
    except Exception as exc:
        return _make_disposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}")


def apply_removal_operations(
    removals: Sequence[Any],
    replacement_by_digest: Mapping[str, Sequence[Any]],
    indexed: Mapping[str, bool],
    remove_location: Callable[[str], Any],
) -> tuple[list[Any], list[str]]:
    outcomes: list[Any] = []
    deferred: list[str] = []
    for op in removals:
        replacements = replacement_by_digest.get(op.previous_entry.source_sha256, ())
        if replacements and not any(indexed.get(repl.locator, False) for repl in replacements):
            deferred.append(op.locator)
            outcomes.append(_make_disposition(op.locator, op.kind, "DEFERRED_REPLACEMENT_FAILED"))
            continue
        outcomes.append(apply_single_removal(op, remove_location))
    return outcomes, deferred


def build_single_entry_manifest(entry: Any, current: Any) -> Any:
    from .source_adapter import MultiSourceManifest

    body = {
        "locator": str(entry.source_path),
        "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return MultiSourceManifest(
        (entry,),
        digest,
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )


def is_clean_reconciliation(result: Any) -> bool:
    return not result.deferred_removals and all(
        item.disposition in _CLEAN_RECONCILE_DISPOSITIONS for item in result.dispositions
    )

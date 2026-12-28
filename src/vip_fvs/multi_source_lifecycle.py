"""Deterministic, explicit-snapshot reconciliation for multi-source indexes.

This module does no discovery and owns no mutable state. Callers provide the
H3-C02 indexing and H3-B02 exact-location removal operations.
"""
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
class _PreflightConfig:
    attestations: Sequence[Mapping[str, Any]] | None
    authorizations: Sequence[Mapping[str, Any]] | None
    authorize_source: Callable[[Any], bool] | None
    output_root: str | Path | None


@dataclass(frozen=True)
class ReconciliationOperation:
    locator: str
    kind: str
    previous_entry: Any | None
    current_entry: Any | None


@dataclass(frozen=True)
class MultiSourceReconciliationPlan:
    operations: tuple[ReconciliationOperation, ...]


@dataclass(frozen=True)
class OperationDisposition:
    locator: str
    kind: str
    disposition: str


@dataclass(frozen=True)
class MultiSourceReconciliationResult:
    plan: MultiSourceReconciliationPlan
    dispositions: tuple[OperationDisposition, ...]
    deferred_removals: tuple[str, ...]
    previous_manifest_digest: str
    current_manifest_digest: str
    generation_id: str
    space_id: str


def _entries_by_locator(manifest: Any) -> dict[str, Any]:
    entries = getattr(manifest, "entries", None)
    if not isinstance(entries, tuple):
        raise TypeError("manifest entries must be a tuple")
    by_locator: dict[str, Any] = {}
    for entry in entries:
        locator = str(entry.source_path)
        if locator in by_locator:
            raise ValueError("duplicate locator")
        by_locator[locator] = entry
    return by_locator


def plan_multi_source_reconciliation(previous: Any, current: Any) -> MultiSourceReconciliationPlan:
    """Classify exact locator strings and order additions/changes before removals."""
    old, new = _entries_by_locator(previous), _entries_by_locator(current)
    operations: list[ReconciliationOperation] = []
    for locator in sorted(old.keys() | new.keys(), key=lambda value: value.encode("utf-8")):
        before, after = old.get(locator), new.get(locator)
        if before is None:
            kind = "ADDED"
        elif after is None:
            kind = "REMOVED"
        elif (before.source_sha256 == after.source_sha256
              and getattr(before, "selected_stream_index", None) == getattr(after, "selected_stream_index", None)):
            kind = "UNCHANGED"
        else:
            kind = "CHANGED"
        operations.append(ReconciliationOperation(locator, kind, before, after))
    order = {"ADDED": 0, "CHANGED": 0, "UNCHANGED": 1, "REMOVED": 2}
    operations.sort(key=lambda op: (order[op.kind], op.locator.encode("utf-8")))
    return MultiSourceReconciliationPlan(tuple(operations))


def _plan_digest(plan: MultiSourceReconciliationPlan) -> str:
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


def _run_reconcile_preflight(
    plan: MultiSourceReconciliationPlan,
    current: Any,
    config: _PreflightConfig,
) -> None:
    if config.authorize_source is None or config.output_root is None:
        from .corpus_admission import CorpusAdmissionError

        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import _preflight_batch, _preflight_source_bytes

    _preflight_batch(
        current.entries,
        attestations=config.attestations,
        authorizations=config.authorizations,
        operation="multi-source-reconcile",
        output_root=Path(config.output_root),
        manifest_digest=current.manifest_digest,
        plan_digest=_plan_digest(plan),
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )
    _preflight_source_bytes(current.entries, config.authorize_source)


def _partition_operations(
    operations: Sequence[ReconciliationOperation],
) -> tuple[
    list[ReconciliationOperation],
    list[ReconciliationOperation],
    list[ReconciliationOperation],
]:
    added_or_changed: list[ReconciliationOperation] = []
    unchanged: list[ReconciliationOperation] = []
    removals: list[ReconciliationOperation] = []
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


def _extract_disposition(detail: Any) -> str | None:
    fallback = detail if isinstance(detail, str) else None
    disposition = getattr(detail, "disposition", fallback)
    return disposition if isinstance(disposition, str) else None


def _classify_index_result(detail: Any) -> tuple[str, bool]:
    disposition = _extract_disposition(detail)
    if disposition in _TERMINAL_FAILURE_DISPOSITIONS:
        return disposition, False
    if disposition not in _SUCCESS_INDEX_DISPOSITIONS:
        return "FAILED:UNKNOWN_INDEX_DISPOSITION", False
    if getattr(detail, "error", None) is not None:
        return "FAILED:INDEX_RESULT_ERROR", False
    return disposition, True


def _apply_added_or_changed(
    added_or_changed: Sequence[ReconciliationOperation],
    index_entry: Callable[[Any], Any],
) -> tuple[dict[str, bool], list[OperationDisposition]]:
    indexed: dict[str, bool] = {}
    outcomes: list[OperationDisposition] = []
    for op in added_or_changed:
        try:
            result_disposition, ok = _classify_index_result(index_entry(op.current_entry))
        except Exception as exc:  # isolate independent operations
            result_disposition = f"FAILED:{type(exc).__name__}:{exc}"
            ok = False
        indexed[op.locator] = ok
        outcomes.append(OperationDisposition(op.locator, op.kind, result_disposition))
    return indexed, outcomes


def _build_replacement_map(
    added_or_changed: Sequence[ReconciliationOperation],
) -> dict[str, list[ReconciliationOperation]]:
    replacement_by_digest: dict[str, list[ReconciliationOperation]] = {}
    for op in added_or_changed:
        if op.current_entry is not None:
            replacement_by_digest.setdefault(op.current_entry.source_sha256, []).append(op)
    return replacement_by_digest


def _has_indexed_replacement(
    replacements: Sequence[ReconciliationOperation],
    indexed: Mapping[str, bool],
) -> bool:
    return any(indexed.get(repl.locator, False) for repl in replacements)


def _remove_single_location(
    op: ReconciliationOperation,
    remove_location: Callable[[str], Any],
) -> OperationDisposition:
    try:
        detail = remove_location(op.locator)
        disposition = "ALREADY_ABSENT" if getattr(detail, "removed", None) is False else "REMOVED"
    except Exception as exc:
        return OperationDisposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}")
    return OperationDisposition(op.locator, op.kind, disposition)


def _apply_removals(
    removals: Sequence[ReconciliationOperation],
    replacement_by_digest: Mapping[str, Sequence[ReconciliationOperation]],
    indexed: Mapping[str, bool],
    remove_location: Callable[[str], Any],
) -> tuple[list[OperationDisposition], list[str]]:
    outcomes: list[OperationDisposition] = []
    deferred: list[str] = []
    for op in removals:
        replacements = replacement_by_digest.get(op.previous_entry.source_sha256, ())
        if replacements and not _has_indexed_replacement(replacements, indexed):
            deferred.append(op.locator)
            outcomes.append(OperationDisposition(op.locator, op.kind, "DEFERRED_REPLACEMENT_FAILED"))
            continue
        outcomes.append(_remove_single_location(op, remove_location))
    return outcomes, deferred


def reconcile_multi_source_manifests(
    previous: Any,
    current: Any,
    *,
    index_entry: Callable[[Any], Any],
    remove_location: Callable[[str], Any],
    generation_id: str,
    space_id: str,
    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
    authorize_source: Callable[[Any], bool] | None = None,
    preflight_output_root: str | Path | None = None,
) -> MultiSourceReconciliationResult:
    """Apply a plan with add/change-before-remove ordering and move protection.

    ``index_entry`` must bind the manifest entry to the accepted H3-C02 API;
    ``remove_location`` must call the H3-B02 exact location-removal API. The
    callbacks make side effects explicit and keep this function testable.
    """
    if not callable(index_entry) or not callable(remove_location):
        raise ValueError("index_entry and remove_location callbacks are required")
    plan = plan_multi_source_reconciliation(previous, current)
    if synthetic_attestations is not None or synthetic_authorizations is not None:
        _run_reconcile_preflight(
            plan,
            current,
            _PreflightConfig(
                attestations=synthetic_attestations,
                authorizations=synthetic_authorizations,
                authorize_source=authorize_source,
                output_root=preflight_output_root,
            ),
        )
    added_or_changed, unchanged, removals = _partition_operations(plan.operations)
    indexed, outcomes = _apply_added_or_changed(added_or_changed, index_entry)
    outcomes.extend(OperationDisposition(op.locator, op.kind, "UNCHANGED") for op in unchanged)
    replacement_by_digest = _build_replacement_map(added_or_changed)
    removal_outcomes, deferred = _apply_removals(
        removals, replacement_by_digest, indexed, remove_location,
    )
    outcomes.extend(removal_outcomes)
    return MultiSourceReconciliationResult(
        plan=plan,
        dispositions=tuple(outcomes),
        deferred_removals=tuple(deferred),
        previous_manifest_digest=previous.manifest_digest,
        current_manifest_digest=current.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
    )


def _single_entry_manifest(entry: Any, current: Any):
    from .source_adapter import MultiSourceManifest

    # The C02 API consumes a closed manifest snapshot. Preserve the exact
    # entry, and use a deterministic digest for this one-operation view.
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


def reconcile_multi_source_index(
    previous: Any,
    current: Any,
    *,
    index_root: Path,
    engine: Any,
    semantic_space: Any,
    image_embedder: Any,
    authorize_source: Callable[[Any], bool],
    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
) -> MultiSourceReconciliationResult:
    """Bind reconciliation to the accepted H3-C02 and H3-B02 APIs."""
    from persistent_local_index.indexer import remove_source_location

    from .multi_source_index import (
        _bind_completed_manifest,
        _check_manifest_binding,
        _ValidatedRecoveryContext,
        index_multi_source_manifest,
    )

    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        plan = plan_multi_source_reconciliation(previous, current)
        _run_reconcile_preflight(
            plan,
            current,
            _PreflightConfig(
                attestations=synthetic_attestations,
                authorizations=synthetic_authorizations,
                authorize_source=authorize_source,
                output_root=index_root,
            ),
        )

    spec = engine.build_generation_spec(semantic_space)
    _check_manifest_binding(index_root, previous, spec.generation_id, spec.space_id)
    recovery_context = _ValidatedRecoveryContext(
        index_root=Path(index_root), previous_manifest=previous,
        current_manifest=current, generation_id=spec.generation_id,
        space_id=spec.space_id,
    )
    if opted_in:
        # Generation setup is caller-controlled and may change a bound source.
        # Revalidate the full current batch before indexing or removals begin.
        from .multi_source_index import _preflight_source_bytes
        _preflight_source_bytes(current.entries, authorize_source)

    def index_entry(entry: Any) -> Any:
        one = _single_entry_manifest(entry, current)
        outcome = index_multi_source_manifest(
            one, index_root=Path(index_root), engine=engine,
            semantic_space=semantic_space, image_embedder=image_embedder,
            authorize_source=authorize_source, _defer_manifest_binding=True,
            _recovery_context=recovery_context,
        )
        if len(outcome.results) != 1:
            raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
        return outcome.results[0]

    result = reconcile_multi_source_manifests(
        previous, current,
        index_entry=index_entry,
        remove_location=lambda locator: remove_source_location(Path(index_root), spec, Path(locator)),
        generation_id=spec.generation_id,
        space_id=spec.space_id,
    )
    if not result.deferred_removals and all(
        item.disposition in _COMPLETE_RECONCILE_DISPOSITIONS
        for item in result.dispositions
    ):
        _bind_completed_manifest(current, index_root, spec.generation_id, spec.space_id)
    return result


__all__ = [
    "MultiSourceReconciliationPlan", "MultiSourceReconciliationResult",
    "OperationDisposition", "ReconciliationOperation",
    "plan_multi_source_reconciliation", "reconcile_multi_source_manifests",
    "reconcile_multi_source_index",
]

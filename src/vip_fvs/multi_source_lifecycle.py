"""Deterministic, explicit-snapshot reconciliation for multi-source indexes.

This module does no discovery and owns no mutable state. Callers provide the
H3-C02 indexing and H3-B02 exact-location removal operations.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence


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
    sealed_receipt_sha256: str | None = None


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
        elif before.source_sha256 == after.source_sha256:
            kind = "UNCHANGED"
        else:
            kind = "CHANGED"
        operations.append(ReconciliationOperation(locator, kind, before, after))
    order = {"ADDED": 0, "CHANGED": 0, "UNCHANGED": 1, "REMOVED": 2}
    operations.sort(key=lambda op: (order[op.kind], op.locator.encode("utf-8")))
    return MultiSourceReconciliationPlan(tuple(operations))


@dataclass(frozen=True)
class _ReconcilePreflight:
    synthetic_attestations: Sequence[Mapping[str, Any]] | None
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None
    authorize_source: Callable[[Any], bool] | None
    output_root: str | Path | None


def _reconcile_plan_digest(plan: MultiSourceReconciliationPlan) -> str:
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
    preflight: _ReconcilePreflight,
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
        plan_digest=_reconcile_plan_digest(plan),
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )
    _preflight_source_bytes(current.entries, preflight.authorize_source)


def _apply_add_change_operations(
    operations: Sequence[ReconciliationOperation],
    index_entry: Callable[[Any], Any],
) -> tuple[dict[str, bool], list[OperationDisposition]]:
    indexed: dict[str, bool] = {}
    outcomes: list[OperationDisposition] = []
    for op in operations:
        try:
            detail = index_entry(op.current_entry)
            disposition = getattr(detail, "disposition", detail if isinstance(detail, str) else "SUCCEEDED")
            indexed[op.locator] = disposition not in {"FAILED", "REFUSED"}
            outcomes.append(OperationDisposition(op.locator, op.kind, str(disposition)))
        except Exception as exc:  # isolate independent operations
            indexed[op.locator] = False
            outcomes.append(OperationDisposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}"))
    return indexed, outcomes


def _replacements_by_digest(
    operations: Sequence[ReconciliationOperation],
) -> dict[str, list[ReconciliationOperation]]:
    by_digest: dict[str, list[ReconciliationOperation]] = {}
    for op in operations:
        if op.current_entry is not None:
            by_digest.setdefault(op.current_entry.source_sha256, []).append(op)
    return by_digest


def _apply_single_removal(
    op: ReconciliationOperation,
    remove_location: Callable[[str], Any],
) -> OperationDisposition:
    try:
        detail = remove_location(op.locator)
        removed = getattr(detail, "removed", None)
        disposition = "ALREADY_ABSENT" if removed is False else "REMOVED"
        return OperationDisposition(op.locator, op.kind, disposition)
    except Exception as exc:
        return OperationDisposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}")


def _apply_removal_operations(
    removals: Sequence[ReconciliationOperation],
    replacement_by_digest: Mapping[str, Sequence[ReconciliationOperation]],
    indexed: Mapping[str, bool],
    remove_location: Callable[[str], Any],
) -> tuple[list[OperationDisposition], list[str]]:
    outcomes: list[OperationDisposition] = []
    deferred: list[str] = []
    for op in removals:
        replacements = replacement_by_digest.get(op.previous_entry.source_sha256, ())
        if replacements and not any(indexed.get(repl.locator, False) for repl in replacements):
            deferred.append(op.locator)
            outcomes.append(OperationDisposition(op.locator, op.kind, "DEFERRED_REPLACEMENT_FAILED"))
            continue
        outcomes.append(_apply_single_removal(op, remove_location))
    return outcomes, deferred


def _build_single_entry_manifest(entry: Any, current: Any) -> Any:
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


def _is_clean_reconciliation(result: MultiSourceReconciliationResult) -> bool:
    clean_dispositions = {
        "INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE",
        "UNCHANGED", "REMOVED", "ALREADY_ABSENT",
    }
    return not result.deferred_removals and all(
        item.disposition in clean_dispositions for item in result.dispositions
    )


def _partition_operations(
    plan: MultiSourceReconciliationPlan,
) -> tuple[
    list[ReconciliationOperation],
    list[ReconciliationOperation],
    list[ReconciliationOperation],
]:
    added_or_changed: list[ReconciliationOperation] = []
    unchanged: list[ReconciliationOperation] = []
    removals: list[ReconciliationOperation] = []
    for op in plan.operations:
        if op.kind in {"ADDED", "CHANGED"}:
            added_or_changed.append(op)
        elif op.kind == "UNCHANGED":
            unchanged.append(op)
        elif op.kind == "REMOVED":
            removals.append(op)
    return added_or_changed, unchanged, removals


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
    seal_checkpoint: Callable[[], Any] | None = None,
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
            _ReconcilePreflight(
                synthetic_attestations=synthetic_attestations,
                synthetic_authorizations=synthetic_authorizations,
                authorize_source=authorize_source,
                output_root=preflight_output_root,
            ),
        )

    added_or_changed, unchanged, removals = _partition_operations(plan)
    indexed, outcomes = _apply_add_change_operations(added_or_changed, index_entry)
    for op in unchanged:
        outcomes.append(OperationDisposition(op.locator, op.kind, "UNCHANGED"))
    removal_outcomes, deferred = _apply_removal_operations(
        removals, _replacements_by_digest(added_or_changed), indexed, remove_location
    )
    outcomes.extend(removal_outcomes)

    from .multi_source_working_window import maybe_seal_reconciliation_checkpoint

    sealed_receipt_sha256 = maybe_seal_reconciliation_checkpoint(outcomes, deferred, seal_checkpoint)
    return MultiSourceReconciliationResult(
        plan=plan,
        dispositions=tuple(outcomes),
        deferred_removals=tuple(deferred),
        previous_manifest_digest=previous.manifest_digest,
        current_manifest_digest=current.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        sealed_receipt_sha256=sealed_receipt_sha256,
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
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
) -> MultiSourceReconciliationResult:
    """Bind reconciliation to the accepted H3-C02 and H3-B02 APIs."""
    from persistent_local_index.indexer import remove_source_location
    from .multi_source_index import _bind_completed_manifest, _preflight_source_bytes, index_multi_source_manifest
    from .multi_source_working_window import (
        WorkingSessionRequest,
        open_working_session,
        run_reconcile_in_session,
    )

    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        _run_reconcile_preflight(
            plan_multi_source_reconciliation(previous, current),
            current,
            _ReconcilePreflight(
                synthetic_attestations=synthetic_attestations,
                synthetic_authorizations=synthetic_authorizations,
                authorize_source=authorize_source,
                output_root=index_root,
            ),
        )

    spec = engine.build_generation_spec(semantic_space)
    if opted_in:
        # Generation setup is caller-controlled and may change a bound source.
        # Revalidate the full current batch before indexing or removals begin.
        _preflight_source_bytes(current.entries, authorize_source)

    session = open_working_session(
        WorkingSessionRequest(
            engine=engine, index_root=Path(index_root), spec=spec,
            image_embedder=image_embedder, base_attestation_sha256=base_attestation_sha256,
            execution_authorization_ref=execution_authorization_ref, require_remove=True,
        )
    )

    def index_entry(entry: Any) -> Any:
        # The C02 API consumes a closed manifest snapshot. Preserve the exact
        # entry, and use a deterministic digest for this one-operation view.
        outcome = index_multi_source_manifest(
            _build_single_entry_manifest(entry, current),
            index_root=Path(index_root), engine=engine,
            semantic_space=semantic_space, image_embedder=image_embedder,
            authorize_source=authorize_source, _defer_manifest_binding=True,
            _working_window=session.window,
        )
        if len(outcome.results) != 1:
            raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
        return outcome.results[0]

    result = run_reconcile_in_session(
        session,
        lambda: reconcile_multi_source_manifests(
            previous, current,
            index_entry=index_entry,
            remove_location=lambda locator: session.remove_location(locator, remove_source_location),
            generation_id=spec.generation_id,
            space_id=spec.space_id,
            seal_checkpoint=session.seal_callback(),
        ),
    )

    if _is_clean_reconciliation(result):
        _bind_completed_manifest(current, index_root, spec.generation_id, spec.space_id)
    return result


__all__ = [
    "MultiSourceReconciliationPlan", "MultiSourceReconciliationResult",
    "OperationDisposition", "ReconciliationOperation",
    "plan_multi_source_reconciliation", "reconcile_multi_source_manifests",
    "reconcile_multi_source_index",
]

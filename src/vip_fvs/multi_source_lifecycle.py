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

from ._multi_source_lifecycle_phases import (
    PreflightConfig,
    apply_added_or_changed,
    apply_removals,
    build_replacement_map,
    is_complete_reconciliation,
    partition_operations,
    run_reconcile_preflight,
)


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
        elif (before.source_sha256 == after.source_sha256
              and getattr(before, "selected_stream_index", None) == getattr(after, "selected_stream_index", None)):
            kind = "UNCHANGED"
        else:
            kind = "CHANGED"
        operations.append(ReconciliationOperation(locator, kind, before, after))
    order = {"ADDED": 0, "CHANGED": 0, "UNCHANGED": 1, "REMOVED": 2}
    operations.sort(key=lambda op: (order[op.kind], op.locator.encode("utf-8")))
    return MultiSourceReconciliationPlan(tuple(operations))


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
    from .multi_source_working_window import maybe_seal_reconciliation_checkpoint

    if not callable(index_entry) or not callable(remove_location):
        raise ValueError("index_entry and remove_location callbacks are required")
    plan = plan_multi_source_reconciliation(previous, current)
    if synthetic_attestations is not None or synthetic_authorizations is not None:
        run_reconcile_preflight(
            plan,
            current,
            PreflightConfig(
                attestations=synthetic_attestations,
                authorizations=synthetic_authorizations,
                authorize_source=authorize_source,
                output_root=preflight_output_root,
            ),
        )
    added_or_changed, unchanged, removals = partition_operations(plan.operations)
    indexed, added_outcomes = apply_added_or_changed(added_or_changed, index_entry)
    replacement_by_digest = build_replacement_map(added_or_changed)
    removal_outcomes, deferred = apply_removals(
        removals, replacement_by_digest, indexed, remove_location,
    )
    outcomes = [OperationDisposition(*item) for item in added_outcomes]
    outcomes.extend(OperationDisposition(op.locator, op.kind, "UNCHANGED") for op in unchanged)
    outcomes.extend(OperationDisposition(*item) for item in removal_outcomes)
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
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
) -> MultiSourceReconciliationResult:
    """Bind reconciliation to the accepted H3-C02 and H3-B02 APIs."""
    from persistent_local_index.indexer import remove_source_location

    from .multi_source_index import (
        _bind_completed_manifest,
        _check_manifest_binding,
        _preflight_source_bytes,
        _ValidatedRecoveryContext,
        index_multi_source_manifest,
    )
    from .multi_source_working_window import (
        WorkingSessionRequest,
        open_working_session,
        run_reconcile_in_session,
    )

    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        plan = plan_multi_source_reconciliation(previous, current)
        run_reconcile_preflight(
            plan,
            current,
            PreflightConfig(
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
        _preflight_source_bytes(current.entries, authorize_source)

    session = open_working_session(
        WorkingSessionRequest(
            engine=engine, index_root=Path(index_root), spec=spec,
            image_embedder=image_embedder, base_attestation_sha256=base_attestation_sha256,
            execution_authorization_ref=execution_authorization_ref, require_remove=True,
        )
    )

    def index_entry(entry: Any) -> Any:
        one = _single_entry_manifest(entry, current)
        outcome = index_multi_source_manifest(
            one,
            index_root=Path(index_root), engine=engine,
            semantic_space=semantic_space, image_embedder=image_embedder,
            authorize_source=authorize_source, _defer_manifest_binding=True,
            _recovery_context=recovery_context,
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
    if is_complete_reconciliation(result):
        _bind_completed_manifest(current, index_root, spec.generation_id, spec.space_id)
    return result


__all__ = [
    "MultiSourceReconciliationPlan", "MultiSourceReconciliationResult",
    "OperationDisposition", "ReconciliationOperation",
    "plan_multi_source_reconciliation", "reconcile_multi_source_manifests",
    "reconcile_multi_source_index",
]

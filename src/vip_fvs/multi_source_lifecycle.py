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

from .multi_source_state_lock import CAS_UNSET as _CAS_UNSET

_BINDABLE_DISPOSITIONS = frozenset({
    "INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE",
    "UNCHANGED", "REMOVED", "ALREADY_ABSENT",
})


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
        elif before.source_sha256 == after.source_sha256:
            kind = "UNCHANGED"
        else:
            kind = "CHANGED"
        operations.append(ReconciliationOperation(locator, kind, before, after))
    order = {"ADDED": 0, "CHANGED": 0, "UNCHANGED": 1, "REMOVED": 2}
    operations.sort(key=lambda op: (order[op.kind], op.locator.encode("utf-8")))
    return MultiSourceReconciliationPlan(tuple(operations))


@dataclass(frozen=True)
class _PreflightOptions:
    attestations: Sequence[Mapping[str, Any]] | None = None
    authorizations: Sequence[Mapping[str, Any]] | None = None
    authorize_source: Callable[[Any], bool] | None = None
    output_root: str | Path | None = None

    @property
    def opted_in(self) -> bool:
        return self.attestations is not None or self.authorizations is not None


def _run_reconciliation_preflight(
    plan: MultiSourceReconciliationPlan,
    current: Any,
    options: _PreflightOptions,
) -> None:
    if not options.opted_in:
        return
    if options.authorize_source is None or options.output_root is None:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import _preflight_batch, _preflight_source_bytes
    plan_body = [
        {"locator": op.locator, "kind": op.kind,
         "old_revision": getattr(op.previous_entry, "revision_id", None),
         "old_digest": getattr(op.previous_entry, "source_sha256", None),
         "new_revision": getattr(op.current_entry, "revision_id", None),
         "new_digest": getattr(op.current_entry, "source_sha256", None)}
        for op in plan.operations
    ]
    plan_digest = hashlib.sha256(json.dumps(plan_body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    _preflight_batch(
        current.entries, attestations=options.attestations, authorizations=options.authorizations,
        operation="multi-source-reconcile", output_root=Path(options.output_root),
        manifest_digest=current.manifest_digest, plan_digest=plan_digest,
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )
    _preflight_source_bytes(current.entries, options.authorize_source)


def _execute_index_operations(
    operations: Sequence[ReconciliationOperation],
    index_entry: Callable[[Any], Any],
) -> tuple[dict[str, bool], dict[str, list[str]], list[OperationDisposition]]:
    indexed: dict[str, bool] = {}
    replacement_by_digest: dict[str, list[str]] = {}
    outcomes: list[OperationDisposition] = []
    for op in operations:
        if op.current_entry is not None:
            replacement_by_digest.setdefault(op.current_entry.source_sha256, []).append(op.locator)
        try:
            detail = index_entry(op.current_entry)
            disposition = getattr(detail, "disposition", detail if isinstance(detail, str) else "SUCCEEDED")
            indexed[op.locator] = disposition not in {"FAILED", "REFUSED"}
            outcomes.append(OperationDisposition(op.locator, op.kind, str(disposition)))
        except Exception as exc:  # isolate independent operations
            indexed[op.locator] = False
            outcomes.append(OperationDisposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}"))
    return indexed, replacement_by_digest, outcomes


def _execute_removal_operations(
    removals: Sequence[ReconciliationOperation],
    indexed: Mapping[str, bool],
    replacement_by_digest: Mapping[str, Sequence[str]],
    remove_location: Callable[[str], Any],
) -> tuple[list[str], list[OperationDisposition]]:
    deferred: list[str] = []
    outcomes: list[OperationDisposition] = []
    for op in removals:
        replacements = replacement_by_digest.get(op.previous_entry.source_sha256, ())
        if replacements and not any(indexed.get(loc, False) for loc in replacements):
            deferred.append(op.locator)
            outcomes.append(OperationDisposition(op.locator, op.kind, "DEFERRED_REPLACEMENT_FAILED"))
            continue
        try:
            detail = remove_location(op.locator)
            disposition = "ALREADY_ABSENT" if getattr(detail, "removed", None) is False else "REMOVED"
            outcomes.append(OperationDisposition(op.locator, op.kind, disposition))
        except Exception as exc:
            outcomes.append(OperationDisposition(op.locator, op.kind, f"FAILED:{type(exc).__name__}:{exc}"))
    return deferred, outcomes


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
    """Apply a plan with add/change-before-remove ordering and move protection."""
    if not callable(index_entry) or not callable(remove_location):
        raise ValueError("index_entry and remove_location callbacks are required")
    plan = plan_multi_source_reconciliation(previous, current)
    preflight = _PreflightOptions(
        synthetic_attestations, synthetic_authorizations, authorize_source, preflight_output_root
    )
    _run_reconciliation_preflight(plan, current, preflight)
    added_or_changed: list[ReconciliationOperation] = []
    unchanged: list[ReconciliationOperation] = []
    removals: list[ReconciliationOperation] = []
    buckets = {"ADDED": added_or_changed, "CHANGED": added_or_changed, "UNCHANGED": unchanged, "REMOVED": removals}
    for op in plan.operations:
        buckets[op.kind].append(op)
    indexed, replacement_by_digest, outcomes = _execute_index_operations(added_or_changed, index_entry)
    outcomes.extend(OperationDisposition(op.locator, op.kind, "UNCHANGED") for op in unchanged)
    deferred, removal_outcomes = _execute_removal_operations(
        removals, indexed, replacement_by_digest, remove_location
    )
    outcomes.extend(removal_outcomes)
    return MultiSourceReconciliationResult(
        plan=plan, dispositions=tuple(outcomes), deferred_removals=tuple(deferred),
        previous_manifest_digest=previous.manifest_digest, current_manifest_digest=current.manifest_digest,
        generation_id=generation_id, space_id=space_id,
    )


def _single_entry_manifest(entry: Any, schema_version: str) -> Any:
    from .source_adapter import MultiSourceManifest

    body = {"locator": str(entry.source_path), "revision_id": entry.revision_id, "source_sha256": entry.source_sha256}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return MultiSourceManifest((entry,), digest, schema_version=schema_version)


def _is_reconciliation_bindable(result: MultiSourceReconciliationResult) -> bool:
    return not result.deferred_removals and all(item.disposition in _BINDABLE_DISPOSITIONS for item in result.dispositions)


def reconcile_multi_source_index(
    previous: Any, current: Any, *, index_root: Path, engine: Any, semantic_space: Any,
    image_embedder: Any, authorize_source: Callable[[Any], bool],
    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
    expected_binding_epoch: Any = _CAS_UNSET, expected_manifest_digest: Any = _CAS_UNSET,
) -> MultiSourceReconciliationResult:
    """Bind reconciliation to the accepted H3-C02 and H3-B02 APIs."""
    from persistent_local_index.indexer import remove_source_location
    from .multi_source_binding import (
        BindingCasExpectation,
        ReconciliationBindingRequest,
        _bind_completed_manifest,
        _locked_reconciliation_transaction,
    )
    from .multi_source_index import _preflight_source_bytes, index_multi_source_manifest

    schema_version = getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1")
    preflight = _PreflightOptions(
        synthetic_attestations, synthetic_authorizations, authorize_source, index_root
    )
    if preflight.opted_in:
        _run_reconciliation_preflight(plan_multi_source_reconciliation(previous, current), current, preflight)

    spec = engine.build_generation_spec(semantic_space)
    if preflight.opted_in:
        _preflight_source_bytes(current.entries, authorize_source)

    def index_entry(entry: Any) -> Any:
        one = _single_entry_manifest(entry, schema_version)
        outcome = index_multi_source_manifest(
            one, index_root=Path(index_root), engine=engine, semantic_space=semantic_space,
            image_embedder=image_embedder, authorize_source=authorize_source, _defer_manifest_binding=True,
        )
        if len(outcome.results) != 1:
            raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
        return outcome.results[0]

    request = ReconciliationBindingRequest(
        index_root=index_root, previous=previous, current=current,
        generation_id=spec.generation_id, space_id=spec.space_id,
        cas=BindingCasExpectation(expected_binding_epoch, expected_manifest_digest),
    )
    with _locked_reconciliation_transaction(request) as transition:
        result = reconcile_multi_source_manifests(
            previous, current, index_entry=index_entry,
            remove_location=lambda locator: remove_source_location(Path(index_root), spec, Path(locator)),
            generation_id=spec.generation_id, space_id=spec.space_id,
        )
        if not transition.already_bound and _is_reconciliation_bindable(result):
            _bind_completed_manifest(
                current, index_root, spec.generation_id, spec.space_id,
                expected_binding_epoch=transition.expected_binding_epoch,
                expected_manifest_digest=transition.expected_manifest_digest,
            )
        return result


__all__ = [
    "MultiSourceReconciliationPlan", "MultiSourceReconciliationResult",
    "OperationDisposition", "ReconciliationOperation",
    "plan_multi_source_reconciliation", "reconcile_multi_source_manifests",
    "reconcile_multi_source_index",
]

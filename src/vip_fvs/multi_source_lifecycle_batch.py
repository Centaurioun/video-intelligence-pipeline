"""Single-commit batch pre-indexing for multi-source lifecycle reconciliation."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .multi_source_batch import engine_supports_batch
from .multi_source_index import MultiSourceManifest, index_multi_source_manifest


@dataclass(frozen=True)
class ReconcileBatchContext:
    """Shared context for pre-indexing ADDED/CHANGED entries in one batch commit."""

    index_root: Path
    engine: Any
    semantic_space: Any
    image_embedder: Any
    authorize_source: Callable[[Any], bool]
    recovery_context: Any = None


def _entry_payload(entry: Any) -> dict[str, Any]:
    return {
        "locator": str(entry.source_path),
        "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
    }


def _digest_payload(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _build_batch_manifest(batch_entries: tuple[Any, ...], current: Any) -> MultiSourceManifest:
    batch_body = [_entry_payload(entry) for entry in batch_entries]
    return MultiSourceManifest(
        batch_entries,
        _digest_payload(batch_body),
        schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
    )


def _collect_batch_entries(plan: Any) -> tuple[Any, ...]:
    return tuple(
        op.current_entry
        for op in plan.operations
        if op.kind in {"ADDED", "CHANGED"} and op.current_entry is not None
    )


def preindex_reconciliation_batch(
    plan: Any,
    current: Any,
    ctx: ReconcileBatchContext,
) -> dict[str, Any]:
    """Batch-index ADDED/CHANGED reconciliation entries when the engine supports batching."""
    if not engine_supports_batch(ctx.engine):
        return {}
    batch_entries = _collect_batch_entries(plan)
    if not batch_entries:
        return {}
    batch_outcome = index_multi_source_manifest(
        _build_batch_manifest(batch_entries, current),
        index_root=Path(ctx.index_root),
        engine=ctx.engine,
        semantic_space=ctx.semantic_space,
        image_embedder=ctx.image_embedder,
        authorize_source=ctx.authorize_source,
        _defer_manifest_binding=True,
        _recovery_context=ctx.recovery_context,
    )
    if len(batch_outcome.results) != len(batch_entries):
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    return {
        str(entry.source_path): item
        for entry, item in zip(batch_entries, batch_outcome.results)
    }


def make_reconcile_index_entry(
    plan: Any,
    current: Any,
    ctx: ReconcileBatchContext,
) -> Callable[[Any], Any]:
    """Build the per-entry indexer callback backed by a single-commit batch pre-index."""
    preindexed = preindex_reconciliation_batch(plan, current, ctx)

    def _index_entry(entry: Any) -> Any:
        cached = preindexed.get(str(entry.source_path))
        if cached is not None:
            return cached
        one = MultiSourceManifest(
            (entry,),
            _digest_payload(_entry_payload(entry)),
            schema_version=getattr(current, "schema_version", "vip_fvs.multi_source_manifest.v1"),
        )
        outcome = index_multi_source_manifest(
            one, index_root=Path(ctx.index_root), engine=ctx.engine,
            semantic_space=ctx.semantic_space, image_embedder=ctx.image_embedder,
            authorize_source=ctx.authorize_source, _defer_manifest_binding=True,
            _recovery_context=ctx.recovery_context,
        )
        if len(outcome.results) != 1:
            raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
        return outcome.results[0]

    return _index_entry

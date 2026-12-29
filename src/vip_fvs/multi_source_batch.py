"""Single-commit batch execution helpers for multi-source manifest indexing."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

_REGULAR_FILE_ERRORS = frozenset({"SOURCE_SYMLINK_REFUSED", "SOURCE_HARDLINK_REFUSED", "SOURCE_UNREADABLE"})


@dataclass(frozen=True)
class ManifestIndexContext:
    """Shared execution context for indexing manifest entries."""

    index_root: Path
    engine: Any
    spec: Any
    image_embedder: Any
    authorize_source: Callable[[Any], bool]
    opted_in: bool


def engine_supports_batch(engine: Any) -> bool:
    has_batch = callable(getattr(engine, "index_sources_batch", None))
    index_source_patched = "index_source" in getattr(engine, "__dict__", {})
    return has_batch and not index_source_patched


def _preflight_entry(entry: Any, ctx: ManifestIndexContext, helpers: dict[str, Callable]) -> Any | None:
    entry_result = helpers["entry_result"]
    if ctx.opted_in:
        return None
    try:
        authorized = ctx.authorize_source(entry)
    except Exception as exc:  # noqa: BLE001 - this source must fail closed
        return entry_result(entry, "FAILED", error=f"AUTHORIZATION_CHECK_FAILED:{type(exc).__name__}")
    if authorized is not True:
        return entry_result(entry, "REFUSED", error="SOURCE_USE_NOT_AUTHORIZED")
    return _check_entry_digest(entry, helpers)


@dataclass(frozen=True)
class _BatchRunState:
    eligible: list[tuple[int, Any]]
    slots: list[Any]
    entry_result: Callable


def _format_digest_value_error(exc: ValueError) -> str:
    code = str(exc)
    return "SOURCE_NOT_REGULAR_FILE" if code in _REGULAR_FILE_ERRORS else f"SOURCE_UNREADABLE:{code}"


def _check_entry_digest(entry: Any, helpers: dict[str, Callable]) -> Any | None:
    entry_result = helpers["entry_result"]
    try:
        actual_digest = helpers["digest_file"](entry.source_path)
    except ValueError as exc:
        return entry_result(entry, "FAILED", error=_format_digest_value_error(exc))
    except OSError as exc:
        return entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}")
    if actual_digest != entry.source_sha256:
        return entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH")
    return None


def _digest_mismatch_result(entry: Any, opted_in: bool, entry_result: Callable) -> Any:
    if opted_in:
        return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
    return entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH_AFTER_INDEX")


def _validate_indexed_identity(entry: Any, indexed: Any, opted_in: bool, entry_result: Callable) -> Any | None:
    if getattr(indexed, "source_sha256", None) != entry.source_sha256:
        return _digest_mismatch_result(entry, opted_in, entry_result)
    source_path = getattr(indexed, "path", str(entry.source_path))
    if str(source_path) != str(entry.source_path):
        return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:ENGINE_SOURCE_PATH_MISMATCH")
    return None


def _index_failed_error(exc: Exception) -> str:
    return f"INDEX_FAILED:{type(exc).__name__}:{exc}"


def _build_indexed_entry_result(
    entry: Any,
    indexed: Any,
    disposition: str,
    entry_result: Callable,
) -> Any:
    return entry_result(
        entry,
        disposition,
        row_start=getattr(indexed, "row_start", None),
        row_end=getattr(indexed, "row_end", None),
        error=getattr(indexed, "error", None),
    )


def _map_indexed_item(entry: Any, indexed: Any, opted_in: bool, entry_result: Callable) -> Any:
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:ENGINE_DISPOSITION_MISSING")
    mismatch = _validate_indexed_identity(entry, indexed, opted_in, entry_result)
    if mismatch is not None:
        return mismatch
    return _build_indexed_entry_result(entry, indexed, disposition, entry_result)


def _partition_entries(
    entries: Sequence[Any],
    ctx: ManifestIndexContext,
    helpers: dict[str, Callable],
) -> _BatchRunState:
    slots: list[Any] = [None] * len(entries)
    eligible: list[tuple[int, Any]] = []
    for idx, entry in enumerate(entries):
        rejection = _preflight_entry(entry, ctx, helpers)
        if rejection is not None:
            slots[idx] = rejection
        else:
            eligible.append((idx, entry))
    return _BatchRunState(eligible=eligible, slots=slots, entry_result=helpers["entry_result"])


def _run_batch_entries(
    entries: Sequence[Any],
    ctx: ManifestIndexContext,
    helpers: dict[str, Callable],
) -> list[Any]:
    state = _partition_entries(entries, ctx, helpers)
    if state.eligible:
        _execute_eligible_batch(state, ctx)
    return [item for item in state.slots if item is not None]


def _apply_batch_results(
    state: _BatchRunState,
    batch_items: Any,
    ctx: ManifestIndexContext,
) -> None:
    if batch_items is None or len(batch_items) != len(state.eligible):
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    for (idx, entry), indexed in zip(state.eligible, batch_items):
        state.slots[idx] = _map_indexed_item(entry, indexed, ctx.opted_in, state.entry_result)


def _fail_remaining_eligible(state: _BatchRunState, err: str) -> None:
    for idx, entry in state.eligible:
        if state.slots[idx] is None:
            state.slots[idx] = state.entry_result(entry, "FAILED", error=err)


def _execute_eligible_batch(state: _BatchRunState, ctx: ManifestIndexContext) -> None:
    try:
        batch_summary = ctx.engine.index_sources_batch(
            [Path(entry.source_path) for _, entry in state.eligible],
            ctx.index_root,
            ctx.spec,
            ctx.image_embedder,
        )
        _apply_batch_results(state, getattr(batch_summary, "results", None), ctx)
    except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
        _fail_remaining_eligible(state, _index_failed_error(exc))


def _run_serial_entry(entry: Any, ctx: ManifestIndexContext, helpers: dict[str, Callable]) -> Any:
    rejection = _preflight_entry(entry, ctx, helpers)
    if rejection is not None:
        return rejection
    entry_result = helpers["entry_result"]
    invoke = helpers.get("invoke_index_source")
    try:
        path = Path(entry.source_path) if ctx.opted_in else entry.source_path
        if invoke is not None:
            summary = invoke(ctx.engine, path, ctx.index_root, ctx.spec, ctx.image_embedder, entry)
        else:
            summary = ctx.engine.index_source(
                Path(entry.source_path), ctx.index_root, ctx.spec, ctx.image_embedder
            )
        indexed = helpers["summary_entry"](summary)
        return _map_indexed_item(entry, indexed, ctx.opted_in, entry_result)
    except Exception as exc:  # noqa: BLE001 - isolate independent source errors
        return entry_result(entry, "FAILED", error=_index_failed_error(exc))


def execute_manifest_entries(
    entries: Sequence[Any],
    ctx: ManifestIndexContext,
    helpers: dict[str, Callable],
) -> list[Any]:
    """Execute manifest entries in one batch commit when supported for schema v3, else serially."""
    if getattr(ctx.spec, "schema_version", None) == 3 and engine_supports_batch(ctx.engine):
        return _run_batch_entries(entries, ctx, helpers)
    return [_run_serial_entry(entry, ctx, helpers) for entry in entries]

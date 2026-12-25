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


def _check_entry_digest(entry: Any, helpers: dict[str, Callable]) -> Any | None:
    entry_result = helpers["entry_result"]
    try:
        actual_digest = helpers["digest_file"](entry.source_path)
    except ValueError as exc:
        code = str(exc)
        err = "SOURCE_NOT_REGULAR_FILE" if code in _REGULAR_FILE_ERRORS else f"SOURCE_UNREADABLE:{code}"
        return entry_result(entry, "FAILED", error=err)
    except OSError as exc:
        return entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}")
    if actual_digest != entry.source_sha256:
        return entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH")
    return None


def _map_indexed_item(entry: Any, indexed: Any, opted_in: bool, entry_result: Callable) -> Any:
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:ENGINE_DISPOSITION_MISSING")
    if getattr(indexed, "source_sha256", None) != entry.source_sha256:
        if opted_in:
            return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
        return entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
    source_path = getattr(indexed, "path", str(entry.source_path))
    if str(source_path) != str(entry.source_path):
        return entry_result(entry, "FAILED", error="INDEX_FAILED:ValueError:ENGINE_SOURCE_PATH_MISMATCH")
    return entry_result(
        entry,
        disposition,
        row_start=getattr(indexed, "row_start", None),
        row_end=getattr(indexed, "row_end", None),
        error=getattr(indexed, "error", None),
    )


def _run_batch_entries(
    entries: Sequence[Any],
    ctx: ManifestIndexContext,
    helpers: dict[str, Callable],
) -> list[Any]:
    entry_result = helpers["entry_result"]
    slots: list[Any] = [None] * len(entries)
    eligible: list[tuple[int, Any]] = []
    for idx, entry in enumerate(entries):
        rejection = _preflight_entry(entry, ctx, helpers)
        if rejection is not None:
            slots[idx] = rejection
        else:
            eligible.append((idx, entry))
    if eligible:
        _execute_eligible_batch(eligible, slots, ctx, entry_result)
    return [item for item in slots if item is not None]


def _apply_batch_results(
    eligible: list[tuple[int, Any]],
    batch_items: Any,
    slots: list[Any],
    ctx: ManifestIndexContext,
    entry_result: Callable,
) -> None:
    if batch_items is None or len(batch_items) != len(eligible):
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    for (idx, entry), indexed in zip(eligible, batch_items):
        slots[idx] = _map_indexed_item(entry, indexed, ctx.opted_in, entry_result)


def _fail_remaining_eligible(
    eligible: list[tuple[int, Any]],
    slots: list[Any],
    err: str,
    entry_result: Callable,
) -> None:
    for idx, entry in eligible:
        if slots[idx] is None:
            slots[idx] = entry_result(entry, "FAILED", error=err)


def _execute_eligible_batch(
    eligible: list[tuple[int, Any]],
    slots: list[Any],
    ctx: ManifestIndexContext,
    entry_result: Callable,
) -> None:
    try:
        batch_summary = ctx.engine.index_sources_batch(
            [Path(entry.source_path) for _, entry in eligible],
            ctx.index_root,
            ctx.spec,
            ctx.image_embedder,
        )
        _apply_batch_results(
            eligible, getattr(batch_summary, "results", None), slots, ctx, entry_result
        )
    except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
        _fail_remaining_eligible(
            eligible, slots, f"INDEX_FAILED:{type(exc).__name__}:{exc}", entry_result
        )


def _run_serial_entry(entry: Any, ctx: ManifestIndexContext, helpers: dict[str, Callable]) -> Any:
    rejection = _preflight_entry(entry, ctx, helpers)
    if rejection is not None:
        return rejection
    entry_result = helpers["entry_result"]
    try:
        summary = ctx.engine.index_source(
            Path(entry.source_path), ctx.index_root, ctx.spec, ctx.image_embedder
        )
        indexed = helpers["summary_entry"](summary)
        return _map_indexed_item(entry, indexed, ctx.opted_in, entry_result)
    except Exception as exc:  # noqa: BLE001 - isolate independent source errors
        return entry_result(entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}")


def execute_manifest_entries(
    entries: Sequence[Any],
    ctx: ManifestIndexContext,
    helpers: dict[str, Callable],
) -> list[Any]:
    """Execute manifest entries in one batch commit when supported, else serially."""
    if engine_supports_batch(ctx.engine):
        return _run_batch_entries(entries, ctx, helpers)
    return [_run_serial_entry(entry, ctx, helpers) for entry in entries]

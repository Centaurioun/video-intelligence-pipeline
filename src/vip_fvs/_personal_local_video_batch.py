from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable, Mapping, Sequence


@dataclass(frozen=True)
class PersonalLocalWindowBatchContext:
    store: object
    identity: object
    runtime: object
    preview: object
    accounting: object
    observe: Callable[..., None]
    error_cls: type[Exception]
    persisted_window_counter: list[int]


def _require_before_deadline(ctx: PersonalLocalWindowBatchContext) -> None:
    elapsed = time.monotonic() - ctx.accounting.started_monotonic
    if elapsed > ctx.preview.max_wall_clock_seconds:
        raise ctx.error_cls("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")


def _validate_single_window_batch(ctx: PersonalLocalWindowBatchContext, batch: object) -> None:
    if len(batch.receipts) != 1:
        raise ctx.error_cls("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
    if batch.vectors.shape[0] != 1:
        raise ctx.error_cls("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")


def _persist_single_window(
    ctx: PersonalLocalWindowBatchContext,
    window: object,
    expected_by_fingerprint: Mapping[str, Mapping[str, object]],
    window_index_and_total: tuple[int, int],
) -> None:
    from persistent_local_index.video_persistence import append_video_window

    _require_before_deadline(ctx)
    ctx.accounting.reserve_build_encoding(budget=ctx.preview.encoding_budget)
    _require_before_deadline(ctx)
    batch = ctx.runtime.encode_video_windows((window,))
    _require_before_deadline(ctx)
    _validate_single_window_batch(ctx, batch)
    ctx.accounting.build_success()
    expected = expected_by_fingerprint[batch.receipts[0].window_fingerprint]
    append_video_window(
        ctx.store,
        window,
        batch.receipts[0],
        expected["occurrence_bindings"],
        batch.vectors[0],
    )
    ctx.persisted_window_counter[0] += 1
    window_index, total_windows = window_index_and_total
    ctx.observe("WINDOW_COMPLETED", completed_windows=window_index, total_windows=total_windows)


def persist_personal_local_windows(
    ctx: PersonalLocalWindowBatchContext,
    windows: Sequence[object],
) -> int:
    expected_by_fingerprint = {
        item["window_fingerprint"]: item for item in ctx.identity.expected_coverage
    }
    total_windows = len(windows)
    for window_index, window in enumerate(windows, 1):
        _persist_single_window(ctx, window, expected_by_fingerprint, (window_index, total_windows))
    return ctx.persisted_window_counter[0]

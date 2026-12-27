from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Sequence


@dataclass(frozen=True)
class OrdinaryV2VideoBatchContext:
    store: object
    paths: object
    workload: object
    video_runtime: object
    binding: object
    expected_scope: object
    release: object
    reservation: object
    validate_binding: Callable[..., None]
    sample_budget: Callable[..., None]
    window_batch_size: int
    denied_error_cls: type[Exception]


def _check_binding(ctx: OrdinaryV2VideoBatchContext) -> None:
    ctx.validate_binding(
        ctx.binding,
        expected_digest=ctx.binding.sha256,
        expected_values=ctx.expected_scope.to_dict(),
        release=ctx.release,
        reservation=ctx.reservation,
        now_utc=datetime.now(timezone.utc),
    )


def _require_remaining_budget(ctx: OrdinaryV2VideoBatchContext, encoded_input_debits: int) -> int:
    remaining = ctx.expected_scope.max_encoded_inputs - encoded_input_debits
    if remaining <= 0:
        raise ctx.denied_error_cls("BUILD_ENCODED_INPUT_BUDGET_EXCEEDED")
    return remaining


def _validate_batch_return(ctx: OrdinaryV2VideoBatchContext, batch: object, expected_count: int) -> None:
    if len(batch.receipts) != expected_count:
        raise ctx.denied_error_cls("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")
    if batch.vectors.shape[0] != expected_count:
        raise ctx.denied_error_cls("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")


def _build_append_items(
    ctx: OrdinaryV2VideoBatchContext,
    window_batch: Sequence[object],
    batch: object,
    offset: int,
) -> tuple[tuple[object, object, object, object], ...]:
    coverage = ctx.workload.expected_coverage
    return tuple(
        (
            window,
            batch.receipts[index],
            coverage[offset + index]["occurrence_bindings"],
            batch.vectors[index],
        )
        for index, window in enumerate(window_batch)
    )


def _encode_and_append_one_batch(
    ctx: OrdinaryV2VideoBatchContext,
    windows: Sequence[object],
    offset: int,
    encoded_input_debits: int,
) -> tuple[int, int]:
    from persistent_local_index import video_persistence

    ctx.sample_budget(ctx.paths)
    _check_binding(ctx)
    remaining = _require_remaining_budget(ctx, encoded_input_debits)
    batch_count = min(ctx.window_batch_size, len(windows) - offset, remaining)
    window_batch = windows[offset:offset + batch_count]
    next_debits = encoded_input_debits + len(window_batch)
    batch = ctx.video_runtime.encode_video_windows(window_batch)
    ctx.sample_budget(ctx.paths)
    _check_binding(ctx)
    _validate_batch_return(ctx, batch, len(window_batch))
    append_items = _build_append_items(ctx, window_batch, batch, offset)
    video_persistence.append_video_windows(ctx.store, append_items)
    ctx.sample_budget(ctx.paths)
    return offset + batch_count, next_debits


def encode_and_append_ordinary_v2_batches(
    ctx: OrdinaryV2VideoBatchContext,
    windows: Sequence[object],
) -> int:
    offset = 0
    encoded_input_debits = 0
    while offset < len(windows):
        offset, encoded_input_debits = _encode_and_append_one_batch(
            ctx, windows, offset, encoded_input_debits
        )
    return encoded_input_debits

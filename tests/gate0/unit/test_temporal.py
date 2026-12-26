"""Unit tests for Gate-0 exact rational math and presentation-order sampling."""
from __future__ import annotations

import pytest

from gate0.adapters.decoder import DecodedFrame
from gate0.inventory import RevisionRef
from gate0.temporal import Rational, build_windows, sample_targets, target_in_window

REV = RevisionRef("rev_temporal", "content_temporal", "synthetic", 0, "config")


def _frame(
    pts: int | None,
    ordinal: int | None,
    identity: str | None,
    *,
    tb: tuple[int, int] = (1, 2),
) -> DecodedFrame:
    return DecodedFrame(pts, tb[0], tb[1], ordinal, ordinal, identity, b"pixels")


def test_rational_orders_by_numeric_value_across_denominators() -> None:
    assert Rational(1, 3) < Rational(1, 2)
    assert not (Rational(1, 2) < Rational(1, 3))
    assert Rational(1, 2) > Rational(1, 3)
    assert Rational(2, 4) <= Rational(1, 2)
    assert Rational(2, 4) >= Rational(1, 2)
    assert Rational(-1, 2) < Rational(-1, 3)
    assert Rational(-1, 3) > Rational(-1, 2)
    assert Rational(2, 3) < Rational(3, 4)
    assert sorted([Rational(1, 2), Rational(1, 3), Rational(-1, 4), Rational(3, 5)]) == [
        Rational(-1, 4),
        Rational(1, 3),
        Rational(1, 2),
        Rational(3, 5),
    ]


def test_rational_non_rational_ordering_returns_not_implemented() -> None:
    half = Rational(1, 2)
    assert half.__lt__(0.5) is NotImplemented
    assert half.__le__(0.5) is NotImplemented
    assert half.__gt__(0.5) is NotImplemented
    assert half.__ge__(0.5) is NotImplemented
    with pytest.raises(TypeError):
        _ = half < 1


@pytest.mark.parametrize(
    "case",
    [
        (True, 1),
        (False, 1),
        (1, True),
        (1, False),
        (True, True),
        (1, 0),
        (1, -2),
    ],
)
def test_rational_rejects_bool_and_non_positive_denominators(case: tuple[object, object]) -> None:
    num, den = case
    with pytest.raises(ValueError):
        Rational(num, den)  # type: ignore[arg-type]


def test_target_in_window_honors_configurable_window_seconds() -> None:
    assert target_in_window(Rational(3, 2), Rational(1, 1), 0, window_seconds=2)
    assert not target_in_window(Rational(2, 1), Rational(1, 1), 0, window_seconds=2)
    assert target_in_window(Rational(5, 1), Rational(7, 2), 0, window_seconds=6)
    assert not target_in_window(Rational(6, 1), Rational(7, 2), 0, window_seconds=6)
    assert not target_in_window(Rational(1, 1), Rational(0, 1), -1, window_seconds=6)


@pytest.mark.parametrize("bad_seconds", [0, -4, True, False])
def test_target_in_window_and_build_windows_reject_invalid_window_seconds(bad_seconds: object) -> None:
    with pytest.raises(ValueError):
        target_in_window(Rational(1, 1), Rational(0, 1), 0, window_seconds=bad_seconds)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        build_windows(1, window_seconds=bad_seconds)  # type: ignore[arg-type]


def test_sample_targets_reorders_b_frames_and_anchors_origin_to_min_pts() -> None:
    # Decode order emits later P-frame (pts=4) before earlier B-frames (pts=-2, pts=0, pts=2).
    frames = [
        _frame(4, 0, "p_late"),
        _frame(-2, 1, "b_earliest"),
        _frame(0, 2, "b_mid"),
        _frame(2, 3, "b_next"),
    ]
    rows = sample_targets(REV, frames, window_count=1)
    by_tick = {row.tick: row for row in rows}
    # Origin must be min(raw_pts_ticks) = -2, so normalized PTS are 0, 1, 2, 3 seconds.
    assert by_tick[0].selected_frame_id == "b_earliest"
    assert by_tick[0].normalized_pts == Rational(0, 1)
    assert by_tick[1].selected_frame_id == "b_mid"
    assert by_tick[1].normalized_pts == Rational(1, 1)
    assert by_tick[2].selected_frame_id == "b_mid"
    assert by_tick[3].selected_frame_id == "b_next"
    assert by_tick[4].selected_frame_id == "b_next"
    assert by_tick[5].selected_frame_id == "p_late"
    assert by_tick[6].selected_frame_id == "p_late"
    assert by_tick[7].coverage_status == "FAILED"
    assert by_tick[7].pts_status == "NO_COVERAGE"


def test_sample_targets_deterministic_tie_break_on_equal_pts() -> None:
    rows_by_ordinal = sample_targets(
        REV,
        [_frame(0, 2, "a_id"), _frame(0, 1, "z_id")],
        window_count=1,
    )
    assert rows_by_ordinal[0].selected_frame_id == "z_id"

    rows_by_identity = sample_targets(
        REV,
        [_frame(0, None, "z_id"), _frame(0, None, "a_id")],
        window_count=1,
    )
    assert rows_by_identity[0].selected_frame_id == "a_id"


def test_sample_targets_passes_window_seconds_to_windows_and_predicate() -> None:
    # With time_base=1/1 and window_seconds=2, window 0 is [0, 2) and window 1 is [2, 4).
    frames = [_frame(0, 0, "f0", tb=(1, 1)), _frame(2, 1, "f2", tb=(1, 1))]
    rows = sample_targets(REV, frames, window_count=2, window_seconds=2)
    w0 = {row.tick: row for row in rows if row.window_id.endswith("_window_0")}
    w1 = {row.tick: row for row in rows if row.window_id.endswith("_window_1")}
    assert w0[0].selected_frame_id == "f0"
    assert w0[1].coverage_status == "FAILED"
    assert w0[1].pts_status == "NO_COVERAGE"
    assert w1[0].selected_frame_id == "f2"
    assert w1[0].normalized_pts == Rational(2, 1)

    # With window_seconds=6, a frame at 5s is inside window 0 [0, 6).
    wide_rows = sample_targets(
        REV,
        [_frame(0, 0, "f0", tb=(1, 1)), _frame(5, 1, "f5", tb=(1, 1))],
        window_count=1,
        window_seconds=6,
    )
    assert wide_rows[7].selected_frame_id == "f5"


def test_sample_targets_preserves_fail_closed_statuses() -> None:
    mixed = sample_targets(
        REV,
        [_frame(4, 0, "a", tb=(1, 2)), _frame(1, 1, "b", tb=(1, 3))],
        window_count=1,
    )
    assert all(row.pts_status == "MIXED_TIME_BASE" and row.coverage_status == "FAILED" for row in mixed)

    no_tie = sample_targets(REV, [_frame(0, None, None)], window_count=1)
    assert no_tie[0].pts_status == "MISSING_TIE_EVIDENCE"
    assert no_tie[0].coverage_status == "FAILED"

    missing_pts = sample_targets(REV, [_frame(0, 0, "ok"), _frame(None, 1, "missing")], window_count=1)
    assert missing_pts[0].selected_frame_id == "ok"
    assert missing_pts[1].pts_status == "MISSING_PTS"

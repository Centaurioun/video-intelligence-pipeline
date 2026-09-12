from fractions import Fraction

import pytest

from gate0.temporal import Rational, normalized_pts, target_in_window


def test_normalized_pts_preserves_nonzero_origin_and_nonunit_timebase():
    assert normalized_pts(110, 100, 1, 10) == Rational(1, 1)


def test_target_predicate_is_half_open_and_does_not_round():
    assert target_in_window(Rational(7, 2), Rational(7, 2), 0)
    assert not target_in_window(Rational(4, 1), Rational(7, 2), 0)
    assert target_in_window(Rational(1, 1), Rational(1, 1), 1)


def test_invalid_time_base_is_rejected():
    with pytest.raises(ValueError, match="time base"):
        normalized_pts(1, 0, 0, 1)

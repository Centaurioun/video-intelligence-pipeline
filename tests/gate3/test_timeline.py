from __future__ import annotations

import pytest
from dataclasses import FrozenInstanceError
from gate3.rational import Rational, TimeBase
from gate3.timeline import TimelineDomain


def test_timeline_domain_defaults_and_fields():
    tb = TimeBase(1, 25)
    domain = TimelineDomain(domain_id="d1", time_base=tb)

    assert domain.domain_id == "d1"
    assert domain.time_base == tb
    assert domain.domain_name == "timeline_time"

    custom_domain = TimelineDomain(
        domain_id="d2", time_base=tb, domain_name="custom_audio_time"
    )
    assert custom_domain.domain_name == "custom_audio_time"


def test_timeline_domain_immutability():
    tb = TimeBase(1, 25)
    domain = TimelineDomain(domain_id="d1", time_base=tb)

    with pytest.raises((FrozenInstanceError, AttributeError)):
        domain.domain_id = "d2"  # type: ignore

    with pytest.raises((FrozenInstanceError, AttributeError)):
        domain.domain_name = "new_name"  # type: ignore


def test_timeline_domain_tick_to_seconds_happy_path():
    tb = TimeBase(1, 25)
    domain = TimelineDomain(domain_id="v_25fps", time_base=tb)

    # 0 ticks -> 0 seconds
    res_zero = domain.tick_to_seconds(0)
    assert isinstance(res_zero, Rational)
    assert res_zero == Rational(0, 1)

    # 25 ticks @ 1/25 tb -> 1 second
    res_one_sec = domain.tick_to_seconds(25)
    assert res_one_sec == Rational(1, 1)

    # NTSC time base (1001/30000) with 30000 ticks -> 1001 seconds
    ntsc_tb = TimeBase(1001, 30000)
    ntsc_domain = TimelineDomain(domain_id="ntsc", time_base=ntsc_tb)
    res_ntsc = ntsc_domain.tick_to_seconds(30000)
    assert res_ntsc == Rational(1001, 1)


def test_timeline_domain_tick_to_seconds_negative_ticks():
    tb = TimeBase(1, 25)
    domain = TimelineDomain(domain_id="v_25fps", time_base=tb)

    # -1 tick
    res_neg_one = domain.tick_to_seconds(-1)
    assert isinstance(res_neg_one, Rational)
    assert res_neg_one == Rational(-1, 25)

    # -1000000 ticks with TimeBase(1, 1000)
    ms_tb = TimeBase(1, 1000)
    ms_domain = TimelineDomain(domain_id="ms", time_base=ms_tb)
    res_neg_ms = ms_domain.tick_to_seconds(-1000000)
    assert res_neg_ms == Rational(-1000, 1)


def test_timeline_domain_tick_to_seconds_extremely_large_ticks():
    tb = TimeBase(1, 90000)
    domain = TimelineDomain(domain_id="pts_90k", time_base=tb)

    large_ticks = 10**18
    res_large = domain.tick_to_seconds(large_ticks)
    assert isinstance(res_large, Rational)
    # 10**18 / 90000 = 10**14 / 9
    assert res_large == Rational(10**14, 9)

    large_neg_ticks = -(10**18)
    res_large_neg = domain.tick_to_seconds(large_neg_ticks)
    assert isinstance(res_large_neg, Rational)
    assert res_large_neg == Rational(-(10**14), 9)


def test_timeline_domain_equality_and_hash():
    tb1 = TimeBase(1, 25)
    tb2 = TimeBase(1, 25)

    d1 = TimelineDomain(domain_id="d1", time_base=tb1)
    d2 = TimelineDomain(domain_id="d1", time_base=tb2)
    d3 = TimelineDomain(domain_id="d2", time_base=tb1)

    assert d1 == d2
    assert hash(d1) == hash(d2)
    assert d1 != d3

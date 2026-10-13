from datetime import datetime, timedelta, timezone

import pytest

from vip_v2_portfolio.profile_a_time import (
    LOCAL_OS_CLOCK_ASSUMED,
    ClockObservation,
    ProfileATimeError,
    assert_snapshot_fresh,
    observe_local_clock,
    resolve_local_time,
)
from vip_v2_portfolio import profile_a_time


BOOT_A = "a95030b5-989f-4209-a5cc-5c20be88bb36"
BOOT_B = "b95030b5-989f-4209-a5cc-5c20be88bb36"
NOW = datetime(2026, 10, 14, 12, 0, tzinfo=timezone.utc)


def observation(wall, monotonic_ns, boot_id=BOOT_A):
    return ClockObservation(wall_utc=wall, monotonic_ns=monotonic_ns, boot_id=boot_id)


def test_first_observation_is_explicitly_an_assumed_baseline():
    resolved = resolve_local_time(observation(NOW, 10))

    assert resolved.now_utc == NOW
    assert resolved.assurance == LOCAL_OS_CLOCK_ASSUMED
    assert resolved.continuity == "INITIAL_BASELINE"
    assert resolved.boot_boundary is False


def test_same_boot_elapsed_wall_and_monotonic_time_are_consistent():
    prior = observation(NOW, 10_000_000_000)
    current = observation(NOW + timedelta(seconds=30), 40_000_000_000)

    resolved = resolve_local_time(current, prior)

    assert resolved.continuity == "SAME_BOOT"
    assert resolved.boot_boundary is False
    assert resolved.now_utc == NOW + timedelta(seconds=30)


def test_same_boot_clock_drift_within_fixed_tolerance_is_accepted():
    prior = observation(NOW, 10_000_000_000)
    current = observation(NOW + timedelta(seconds=31.5), 40_000_000_000)

    assert resolve_local_time(current, prior).continuity == "SAME_BOOT"


def test_sleep_with_both_observed_clocks_advancing_is_accepted():
    prior = observation(NOW, 10_000_000_000)
    current = observation(NOW + timedelta(hours=1), 3_610_000_000_000)

    assert resolve_local_time(current, prior).continuity == "SAME_BOOT"


def test_sleep_clock_disagreement_is_refused_without_adjustment():
    prior = observation(NOW, 10_000_000_000)
    current = observation(NOW + timedelta(hours=1), 10_000_000_000)

    with pytest.raises(ProfileATimeError, match="discontinuous|inconsistent"):
        resolve_local_time(current, prior)


@pytest.mark.parametrize(
    ("current", "previous", "message"),
    [
        (observation(NOW - timedelta(seconds=1), 11_000_000_000), observation(NOW, 10_000_000_000), "backward"),
        (observation(NOW + timedelta(seconds=1), 9_000_000_000), observation(NOW, 10_000_000_000), "monotonic"),
        (observation(NOW + timedelta(seconds=5), 11_000_000_000), observation(NOW, 10_000_000_000), "discontinuous|inconsistent"),
    ],
)
def test_same_boot_rollback_reversal_and_discontinuity_fail_closed(current, previous, message):
    with pytest.raises(ProfileATimeError, match=message):
        resolve_local_time(current, previous)


def test_reboot_never_compares_monotonic_values_and_marks_assumption():
    previous = observation(NOW, 99_000_000_000, BOOT_A)
    current = observation(NOW + timedelta(days=1), 1_000_000, BOOT_B)

    resolved = resolve_local_time(current, previous)

    assert resolved.continuity == "BOOT_BOUNDARY_ASSUMED"
    assert resolved.boot_boundary is True
    assert resolved.assurance == LOCAL_OS_CLOCK_ASSUMED


def test_reboot_with_wall_clock_rollback_fails_closed():
    previous = observation(NOW, 99_000_000_000, BOOT_A)
    current = observation(NOW - timedelta(seconds=1), 1_000_000, BOOT_B)

    with pytest.raises(ProfileATimeError, match="backward"):
        resolve_local_time(current, previous)


def test_observation_uses_injected_wall_monotonic_and_boot_sources():
    seen = []

    result = observe_local_clock(
        wall_clock=lambda: NOW,
        monotonic_clock_ns=lambda: 123,
        boot_id_reader=lambda: seen.append("read") or BOOT_A.upper(),
    )

    assert result == observation(NOW, 123)
    assert seen == ["read"]


def test_default_boot_identity_uses_fixed_read_only_macos_sysctl(monkeypatch):
    calls = []

    def run(*args, **kwargs):
        calls.append((args, kwargs))
        return profile_a_time.subprocess.CompletedProcess(args[0], 0, stdout=BOOT_A.upper() + "\n", stderr="")

    monkeypatch.setattr(profile_a_time.subprocess, "run", run)
    result = observe_local_clock(wall_clock=lambda: NOW, monotonic_clock_ns=lambda: 123)

    assert result.boot_id == BOOT_A
    assert calls == [
        ((["/usr/sbin/sysctl", "-n", "kern.bootsessionuuid"],), {
            "check": True,
            "capture_output": True,
            "shell": False,
            "text": True,
            "timeout": 2,
        })
    ]


def test_boot_identity_lookup_failure_fails_closed(monkeypatch):
    def fail(*_args, **_kwargs):
        raise FileNotFoundError("sysctl unavailable")

    monkeypatch.setattr(profile_a_time.subprocess, "run", fail)
    with pytest.raises(ProfileATimeError, match="boot-session identity is unavailable"):
        observe_local_clock(wall_clock=lambda: NOW, monotonic_clock_ns=lambda: 123)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"wall_clock": lambda: NOW.replace(tzinfo=None)},
        {"wall_clock": lambda: NOW.astimezone(timezone(timedelta(hours=1)))},
        {"monotonic_clock_ns": lambda: -1},
        {"monotonic_clock_ns": lambda: True},
        {"boot_id_reader": lambda: ""},
        {"boot_id_reader": lambda: "not-a-uuid"},
    ],
)
def test_missing_or_malformed_os_clock_inputs_fail_closed(kwargs):
    sources = {
        "wall_clock": lambda: NOW,
        "monotonic_clock_ns": lambda: 1,
        "boot_id_reader": lambda: BOOT_A,
    }
    sources.update(kwargs)

    with pytest.raises(ProfileATimeError):
        observe_local_clock(**sources)


@pytest.mark.parametrize("generated_at", [None, "not-a-timestamp", "2026-10-14T11:59:00"])
def test_missing_malformed_or_naive_snapshot_time_is_refused(generated_at):
    resolved = resolve_local_time(observation(NOW, 1))

    with pytest.raises(ProfileATimeError):
        assert_snapshot_fresh(generated_at, resolved)


def test_snapshot_at_exactly_3600_seconds_is_fresh():
    resolved = resolve_local_time(observation(NOW, 1))

    assert_snapshot_fresh((NOW - timedelta(seconds=3600)).isoformat(), resolved) == 3600


def test_stale_snapshot_is_refused():
    resolved = resolve_local_time(observation(NOW, 1))

    with pytest.raises(ProfileATimeError, match="stale"):
        assert_snapshot_fresh((NOW - timedelta(seconds=3600, microseconds=1)).isoformat(), resolved)


def test_future_snapshot_is_refused():
    resolved = resolve_local_time(observation(NOW, 1))

    with pytest.raises(ProfileATimeError, match="future"):
        assert_snapshot_fresh((NOW + timedelta(microseconds=1)).isoformat(), resolved)

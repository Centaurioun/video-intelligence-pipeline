"""Profile A local OS clock assumptions for VIP V2 revocation freshness.

This module does not authenticate UTC. It validates caller-supplied clock
observations and reports ``LOCAL_OS_CLOCK_ASSUMED``. A caller owns durable
retention of the prior observation and must supply it to check continuity.
The current boot UUID is read from macOS ``kern.bootsessionuuid``. At a boot
boundary, nondecreasing OS wall time is accepted without monotonic comparison;
a forward local clock manipulation across that boundary may therefore evade
detection and is outside the accepted Profile A threat model.
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable
from uuid import UUID


LOCAL_OS_CLOCK_ASSUMED = "LOCAL_OS_CLOCK_ASSUMED"
REVOCATION_SNAPSHOT_MAX_AGE_SECONDS = 3600
MAX_SAME_BOOT_CLOCK_DISAGREEMENT_SECONDS = 2.0


class ProfileATimeError(ValueError):
    """Raised when local clock evidence is missing or inconsistent."""


@dataclass(frozen=True, slots=True)
class ClockObservation:
    wall_utc: datetime
    monotonic_ns: int
    boot_id: str


@dataclass(frozen=True, slots=True)
class ResolvedLocalTime:
    now_utc: datetime
    assurance: str
    continuity: str
    boot_boundary: bool


def _utc_datetime(value: object, *, label: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ProfileATimeError(f"{label} must be a timezone-aware UTC datetime")
    try:
        offset = value.utcoffset()
    except Exception as exc:
        raise ProfileATimeError(f"{label} timezone could not be validated") from exc
    if offset != timedelta(0):
        raise ProfileATimeError(f"{label} must use UTC")
    return value.astimezone(timezone.utc)


def _boot_uuid(value: object) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ProfileATimeError("boot-session identity is missing or malformed")
    try:
        parsed = UUID(value)
    except (ValueError, AttributeError) as exc:
        raise ProfileATimeError("boot-session identity is not a UUID") from exc
    normalized = str(parsed)
    if value.lower() != normalized:
        raise ProfileATimeError("boot-session identity is not a canonical UUID")
    return normalized


def _read_boot_session_uuid() -> str:
    try:
        result = subprocess.run(
            ["/usr/sbin/sysctl", "-n", "kern.bootsessionuuid"],
            check=True,
            capture_output=True,
            shell=False,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProfileATimeError("macOS boot-session identity is unavailable") from exc
    return _boot_uuid(result.stdout.strip())


def _validate_observation(observation: object) -> tuple[datetime, int, str]:
    if not isinstance(observation, ClockObservation):
        raise ProfileATimeError("clock observation is missing or malformed")
    wall = _utc_datetime(observation.wall_utc, label="wall clock")
    if type(observation.monotonic_ns) is not int or observation.monotonic_ns < 0:
        raise ProfileATimeError("monotonic clock reading is missing or malformed")
    return wall, observation.monotonic_ns, _boot_uuid(observation.boot_id)


def observe_local_clock(
    *,
    wall_clock: Callable[[], datetime] | None = None,
    monotonic_clock_ns: Callable[[], int] | None = None,
    boot_id_reader: Callable[[], str] | None = None,
) -> ClockObservation:
    wall_reader = wall_clock or (lambda: datetime.now(timezone.utc))
    monotonic_reader = monotonic_clock_ns or time.monotonic_ns
    boot_reader = boot_id_reader or _read_boot_session_uuid
    try:
        observation = ClockObservation(
            wall_utc=wall_reader(),
            monotonic_ns=monotonic_reader(),
            boot_id=_boot_uuid(boot_reader()),
        )
    except ProfileATimeError:
        raise
    except Exception as exc:
        raise ProfileATimeError("local OS clock observation failed") from exc
    _validate_observation(observation)
    return observation


def resolve_local_time(
    current: ClockObservation,
    previous: ClockObservation | None = None,
) -> ResolvedLocalTime:
    wall, monotonic_ns, boot_id = _validate_observation(current)
    if previous is None:
        return ResolvedLocalTime(wall, LOCAL_OS_CLOCK_ASSUMED, "INITIAL_BASELINE", False)

    previous_wall, previous_monotonic_ns, previous_boot_id = _validate_observation(previous)
    if wall < previous_wall:
        raise ProfileATimeError("OS wall clock moved backward")

    if boot_id != previous_boot_id:
        return ResolvedLocalTime(wall, LOCAL_OS_CLOCK_ASSUMED, "BOOT_BOUNDARY_ASSUMED", True)

    if monotonic_ns < previous_monotonic_ns:
        raise ProfileATimeError("same-boot monotonic clock moved backward")
    wall_delta = (wall - previous_wall).total_seconds()
    monotonic_delta = (monotonic_ns - previous_monotonic_ns) / 1_000_000_000
    if abs(wall_delta - monotonic_delta) > MAX_SAME_BOOT_CLOCK_DISAGREEMENT_SECONDS:
        raise ProfileATimeError("same-boot clock evidence is discontinuous or inconsistent")
    return ResolvedLocalTime(wall, LOCAL_OS_CLOCK_ASSUMED, "SAME_BOOT", False)


def assert_snapshot_fresh(
    generated_at: str | datetime | None,
    resolved_time: ResolvedLocalTime,
) -> float:
    if not isinstance(resolved_time, ResolvedLocalTime) or resolved_time.assurance != LOCAL_OS_CLOCK_ASSUMED:
        raise ProfileATimeError("Profile A local OS clock evidence is required")
    now = _utc_datetime(resolved_time.now_utc, label="resolved wall clock")
    if isinstance(generated_at, str):
        try:
            snapshot_time = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ProfileATimeError("snapshot timestamp is malformed") from exc
    elif isinstance(generated_at, datetime):
        snapshot_time = generated_at
    else:
        raise ProfileATimeError("snapshot timestamp is missing or malformed")
    snapshot_time = _utc_datetime(snapshot_time, label="snapshot timestamp")
    age = (now - snapshot_time).total_seconds()
    if age < 0:
        raise ProfileATimeError("snapshot timestamp is in the future")
    if age > REVOCATION_SNAPSHOT_MAX_AGE_SECONDS:
        raise ProfileATimeError("snapshot is stale")
    return age

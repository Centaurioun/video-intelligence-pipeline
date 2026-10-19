from __future__ import annotations

import json
import os
import pathlib
import time
from unittest.mock import patch

import pytest

from gate3.lease import (
    DISK_CEILING_MIB,
    MAX_CONCURRENCY,
    STALE_LOCK_AGE_SECONDS,
    WALL_CLOCK_CEILING_SECONDS,
    Lease,
    _describe_lock_owner,
    _is_number,
    _lock_is_stale,
    _lock_owner_liveness,
    _pid_is_provably_alive,
    _read_lock_record,
    directory_mib,
    resource_consistency_errors,
)


def test_is_number():
    assert _is_number(10) is True
    assert _is_number(10.5) is True
    assert _is_number(True) is False
    assert _is_number("10") is False
    assert _is_number(None) is False


def test_read_lock_record_success_and_failures(tmp_path):
    lock_file = tmp_path / "test.lock"

    # Success case
    data = {"owner_pid": 1234, "attempt_id": "att-1"}
    lock_file.write_text(json.dumps(data))
    assert _read_lock_record(lock_file) == data

    # Invalid JSON case
    lock_file.write_text("invalid json {")
    assert _read_lock_record(lock_file) is None

    # Missing file case
    non_existent = tmp_path / "missing.lock"
    assert _read_lock_record(non_existent) is None

    # Mock Exception on read_text
    with patch.object(pathlib.Path, "read_text", side_effect=PermissionError("Permission denied")):
        assert _read_lock_record(lock_file) is None


def test_pid_is_provably_alive():
    current_pid = os.getpid()
    assert _pid_is_provably_alive(current_pid) is True

    # ProcessLookupError case
    with patch("os.kill", side_effect=ProcessLookupError()):
        assert _pid_is_provably_alive(999999) is False

    # OSError (e.g. EPERM) case
    with patch("os.kill", side_effect=OSError("Operation not permitted")):
        assert _pid_is_provably_alive(1) is True


def test_lock_owner_liveness():
    assert _lock_owner_liveness("not a dict") is None
    assert _lock_owner_liveness({}) is None
    assert _lock_owner_liveness({"owner_pid": "123"}) is None
    assert _lock_owner_liveness({"owner_pid": True}) is None

    current_pid = os.getpid()
    assert _lock_owner_liveness({"owner_pid": current_pid}) is True

    with patch("gate3.lease._pid_is_provably_alive", return_value=False):
        assert _lock_owner_liveness({"owner_pid": 999999}) is False


def test_lock_is_stale(tmp_path):
    lock_path = tmp_path / "lease.lock"

    # Released lock
    lock_path.write_text(json.dumps({"owner_pid": os.getpid(), "released_at": time.time()}))
    assert _lock_is_stale(lock_path) is True

    # Alive owner -> not stale
    lock_path.write_text(json.dumps({"owner_pid": os.getpid()}))
    assert _lock_is_stale(lock_path) is False

    # Dead owner -> stale
    with patch("gate3.lease._lock_owner_liveness", return_value=False):
        lock_path.write_text(json.dumps({"owner_pid": 999999}))
        assert _lock_is_stale(lock_path) is True

    # Unreadable / no pid, but acquired_at exists
    old_time = time.time() - (STALE_LOCK_AGE_SECONDS + 10)
    lock_path.write_text(json.dumps({"acquired_at": old_time}))
    assert _lock_is_stale(lock_path) is True

    recent_time = time.time()
    lock_path.write_text(json.dumps({"acquired_at": recent_time}))
    assert _lock_is_stale(lock_path) is False

    # No acquired_at, dict record
    lock_path.write_text(json.dumps({"foo": "bar"}))
    assert _lock_is_stale(lock_path) is False

    # Non-dict record fallback to stat mtime
    lock_path.write_text("corrupted content")
    assert _lock_is_stale(lock_path) is False

    # Non-dict record with old file modification time
    old_mtime = time.time() - (STALE_LOCK_AGE_SECONDS + 10)
    os.utime(str(lock_path), (old_mtime, old_mtime))
    assert _lock_is_stale(lock_path) is True

    # Stat error on missing file
    assert _lock_is_stale(tmp_path / "non_existent.lock") is False


def test_describe_lock_owner(tmp_path):
    lock_path = tmp_path / "lease.lock"
    lock_path.write_text(json.dumps({"owner_pid": 1234, "attempt_id": "att-42"}))
    assert _describe_lock_owner(lock_path) == "owner_pid=1234 attempt_id='att-42'"

    lock_path.write_text("corrupted")
    assert _describe_lock_owner(lock_path) == "unreadable lock record"


def test_directory_mib(tmp_path):
    sub_dir = tmp_path / "subdir"
    sub_dir.mkdir()
    f1 = sub_dir / "f1.bin"
    f1.write_bytes(b"x" * 1024 * 1024)

    assert pytest.approx(directory_mib(tmp_path), 0.01) == 1.0

    # Test OSError during os.path.getsize
    with patch("os.path.getsize", side_effect=OSError("File unreadable")):
        assert directory_mib(tmp_path) == 0.0


def test_resource_consistency_errors():
    assert resource_consistency_errors("not a dict") == ["RESOURCE_EVIDENCE_NOT_OBJECT"]

    # Valid record
    valid = {
        "observed_wall_clock_seconds": 10,
        "observed_peak_disk_mib": 10,
        "observed_max_heavy_children": 1,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS, "disk_mib": DISK_CEILING_MIB, "concurrency": MAX_CONCURRENCY},
        "resource_failure": None,
    }
    assert resource_consistency_errors(valid) == []

    # Ceiling violations
    violated = dict(valid)
    violated["observed_wall_clock_seconds"] = WALL_CLOCK_CEILING_SECONDS + 1
    assert "RESOURCE_CEILING_WALL_CLOCK_EXCEEDED" in resource_consistency_errors(violated)
    assert "RESOURCE_EVIDENCE_INCONSISTENT_FAILURE_VERDICT" in resource_consistency_errors(violated)

    # Inconsistent ceiling declaration
    declared_bad = dict(valid)
    declared_bad["ceilings"] = {"wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS + 100}
    assert "RESOURCE_EVIDENCE_INCONSISTENT_CEILINGS" in resource_consistency_errors(declared_bad)

    # Invalid field types
    bad_types = dict(valid)
    bad_types["observed_wall_clock_seconds"] = "10 seconds"
    assert "RESOURCE_EVIDENCE_INCONSISTENT_OBSERVED_WALL_CLOCK_SECONDS" in resource_consistency_errors(bad_types)


def test_lease_normal_lifecycle(tmp_path):
    evidence_dir = tmp_path / "evidence"
    lock_file = tmp_path / "custom.lock"

    with patch("gate3.lease._lock_path", return_value=lock_file):
        lease = Lease(evidence_dir=evidence_dir, run_id="run-1", attempt_id="att-1")
        assert lease.elapsed_seconds == 0

        with lease:
            assert lock_file.exists()
            assert lease.elapsed_seconds > 0
            with pytest.raises(RuntimeError, match="whole-suite wall clock is not complete"):
                _ = lease.observed_wall_clock_seconds

            lease.phase_enter("phase1")
            lease.heavy_child_enter()
            lease.sample_disk()
            lease.heavy_child_exit()
            lease.phase_exit("phase1")

        # Lock file should be removed after normal exit
        assert not lock_file.exists()
        assert lease.observed_wall_clock_seconds > 0

        ev = lease.evidence()
        assert ev["run_id"] == "run-1"
        assert ev["attempt_id"] == "att-1"
        assert ev["suite_completed"] is True
        assert (evidence_dir / "lease-evidence.json").exists()


def test_lease_acquisition_failure_when_held_by_active_process(tmp_path):
    lock_file = tmp_path / "held.lock"
    lock_file.write_text(json.dumps({"owner_pid": os.getpid(), "attempt_id": "existing-att"}))

    with patch("gate3.lease._lock_path", return_value=lock_file):
        lease = Lease(evidence_dir=tmp_path)
        with pytest.raises(RuntimeError) as exc_info:
            with lease:
                pass
        assert "lease held: owner_pid=" in str(exc_info.value)
        assert "attempt_id='existing-att'" in str(exc_info.value)


def test_lease_acquisition_failure_when_stale_recovery_race_lost(tmp_path):
    lock_file = tmp_path / "stale.lock"
    # Create stale lock
    lock_file.write_text(json.dumps({"owner_pid": 999999, "attempt_id": "stale-att"}))

    with patch("gate3.lease._lock_path", return_value=lock_file):
        with patch("gate3.lease._lock_is_stale", return_value=True):
            with patch.object(Lease, "_recover_stale_lock", return_value=False):
                lease = Lease(evidence_dir=tmp_path)
                with pytest.raises(RuntimeError, match="lease held: stale-lock recovery lost the race"):
                    with lease:
                        pass


def test_lease_stale_recovery_success(tmp_path):
    lock_file = tmp_path / "stale_recoverable.lock"
    lock_file.write_text(json.dumps({"owner_pid": 999999, "attempt_id": "stale-att"}))

    with patch("gate3.lease._lock_path", return_value=lock_file):
        with patch("gate3.lease._lock_is_stale", return_value=True):
            lease = Lease(evidence_dir=tmp_path, attempt_id="new-att")
            with lease:
                assert lease._recovered is True
                # Lock file should exist during execution
                assert lock_file.exists()

            # Upon exit of a recovered lease, lock should persist released record
            assert lock_file.exists()
            record = json.loads(lock_file.read_text())
            assert record["attempt_id"] == "new-att"
            assert record["suite_completed"] is True
            assert "released_at" in record


def test_lease_write_lock_exclusive_os_link_fallback(tmp_path):
    lock_file = tmp_path / "fallback.lock"

    with patch("gate3.lease._lock_path", return_value=lock_file):
        lease = Lease(evidence_dir=tmp_path)
        # Mock os.link raising OSError to trigger fallback branch
        with patch("os.link", side_effect=OSError("link not supported")):
            with lease:
                assert lock_file.exists()

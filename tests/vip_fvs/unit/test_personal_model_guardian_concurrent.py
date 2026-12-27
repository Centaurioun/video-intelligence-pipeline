"""Deterministic concurrent regression tests for WorkerGuardian and PersonalModelController.

Zero real model loading and zero torch imports.
"""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import socket
import stat
import tempfile
import threading
import time
from typing import Any

import pytest

from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import GuardianError, WorkerGuardian
from vip_fvs.personal_model_ipc import ReleaseIdentity


def _echo_worker(connection, marker_path: str | None = None):
    if marker_path is not None:
        with open(marker_path, "a", encoding="utf-8") as handle:
            handle.write("started\n")
    connection.send({"kind": "ready"})
    while True:
        if connection.poll(0.05):
            message = connection.recv()
            if message.get("kind") == "close":
                return
            connection.send({"kind": "result", "value": message.get("value")})


def _exit_on_signal_worker(connection, signal_path: str):
    connection.send({"kind": "ready"})
    while True:
        if Path(signal_path).exists():
            os._exit(0)
        if connection.poll(0.02):
            message = connection.recv()
            if message.get("kind") == "close":
                return
            connection.send({"kind": "result", "value": message.get("value")})


def _blocking_worker(connection, active_dir: str):
    connection.send({"kind": "ready"})
    while True:
        if connection.poll(0.02):
            message = connection.recv()
            if message.get("kind") == "close":
                return
            if message.get("kind") == "slow_block":
                req_id = message.get("request_id", "unknown")
                (Path(active_dir) / req_id).write_text("active", encoding="utf-8")
                deadline = time.monotonic() + 10.0
                while time.monotonic() < deadline:
                    if connection.poll(0.02):
                        inner = connection.recv()
                        if inner.get("kind") == "close":
                            return
                return
            connection.send({"kind": "result", "value": message.get("value")})


class _FakeGuardian:
    lifecycle = "READY"
    guardian_alive = True

    def request(self, message: dict[str, Any], *, timeout: float = 30.0) -> dict[str, Any]:
        return {"kind": "result", "echo": message.get("operation")}

    def restart(self, *, timeout: float = 30.0) -> None:
        self.lifecycle = "READY"


def _make_release() -> ReleaseIdentity:
    return ReleaseIdentity(
        release_id="test-release-v1",
        revision="rev-1",
        profile_fingerprint="a" * 64,
    )


def test_concurrent_startup_lock_contention_barrier_4(tmp_path: Path) -> None:
    lock_path = tmp_path / "startup.lock"
    barrier = threading.Barrier(4)
    winners: list[WorkerGuardian] = []
    errors: list[str] = []
    result_lock = threading.Lock()

    def attempt() -> None:
        barrier.wait()
        try:
            guardian = WorkerGuardian(
                lock_path,
                _echo_worker,
                (),
                startup_timeout=5.0,
                termination_grace=0.5,
            )
        except GuardianError as exc:
            with result_lock:
                errors.append(str(exc))
            return
        with result_lock:
            winners.append(guardian)

    threads = [threading.Thread(target=attempt) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15.0)
        assert not t.is_alive()

    try:
        assert len(winners) == 1
        assert len(errors) == 3
        assert all(code == "WORKER_LOCK_BUSY" for code in errors)
        winner = winners[0]
        assert winner.lifecycle == "READY"
        assert winner.request({"value": "ok"}, timeout=2.0) == {"kind": "result", "value": "ok"}
    finally:
        for w in winners:
            w.close()

    replacement = WorkerGuardian(lock_path, _echo_worker, (), startup_timeout=5.0, termination_grace=0.5)
    try:
        assert replacement.lifecycle == "READY"
    finally:
        replacement.close()


@pytest.fixture
def short_socket_dir(tmp_path: Path):
    if len(str(tmp_path / "controller.sock").encode("utf-8")) <= 95:
        yield tmp_path
        return
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-") as td:
        sock_dir = Path(td)
        os.chmod(sock_dir, 0o700)
        info = sock_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700
        yield sock_dir


def test_simultaneous_controller_spawn_admits_strictly_one_owner(short_socket_dir: Path) -> None:
    sock_path = short_socket_dir / "controller.sock"
    release = _make_release()
    fake = _FakeGuardian()
    barrier = threading.Barrier(4)
    winners: list[PersonalModelController] = []
    errors: list[BaseException] = []
    result_lock = threading.Lock()

    def attempt() -> None:
        barrier.wait()
        try:
            ctrl = PersonalModelController(sock_path, fake, release)  # type: ignore[arg-type]
        except FileExistsError as exc:
            with result_lock:
                errors.append(exc)
            return
        with result_lock:
            winners.append(ctrl)

    threads = [threading.Thread(target=attempt) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10.0)
        assert not t.is_alive()

    try:
        assert len(winners) == 1
        assert len(errors) == 3
        assert sock_path.exists()
        # No leaked temporary link files (.o*)
        assert [p for p in short_socket_dir.iterdir() if p.name.startswith(".o")] == []
    finally:
        for w in winners:
            w.close()

    assert not sock_path.exists()


def test_idle_worker_exited_request_and_single_flight_restart_stress_20_cycles(tmp_path: Path) -> None:
    lock_path = tmp_path / "startup.lock"
    signal_path = tmp_path / "exit-signal"
    guardian = WorkerGuardian(
        lock_path,
        _exit_on_signal_worker,
        (str(signal_path),),
        startup_timeout=5.0,
        termination_grace=0.5,
    )
    try:
        for cycle in range(20):
            signal_path.write_text(f"exit-{cycle}", encoding="utf-8")
            # Wait briefly for guardian to observe idle exit.
            time.sleep(0.08)
            with pytest.raises(GuardianError):
                guardian.request({"value": f"stale-{cycle}"}, timeout=2.0)
            signal_path.unlink(missing_ok=True)
            guardian.restart(timeout=5.0)
            assert guardian.lifecycle == "READY"
            assert guardian.request({"value": f"cycle-{cycle}"}, timeout=2.0) == {
                "kind": "result",
                "value": f"cycle-{cycle}",
            }
    finally:
        signal_path.unlink(missing_ok=True)
        guardian.close()


def test_active_abort_active_cancel_and_single_flight_restart_stress(tmp_path: Path) -> None:
    lock_path = tmp_path / "startup.lock"
    active_dir = tmp_path / "active"
    active_dir.mkdir()
    guardian = WorkerGuardian(
        lock_path,
        _blocking_worker,
        (str(active_dir),),
        startup_timeout=5.0,
        termination_grace=0.5,
    )
    try:
        for cycle in range(5):
            req_id = f"req-{cycle}"
            caught: list[GuardianError] = []

            def run_request() -> None:
                try:
                    guardian.request({"kind": "slow_block", "request_id": req_id}, timeout=5.0)
                except GuardianError as exc:
                    caught.append(exc)

            worker_thread = threading.Thread(target=run_request)
            worker_thread.start()

            marker = active_dir / req_id
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and not marker.exists():
                time.sleep(0.01)
            assert marker.exists(), f"cycle {cycle}: request did not enter active state"

            assert guardian.abort_active(req_id) is True
            worker_thread.join(timeout=6.0)
            assert not worker_thread.is_alive()
            assert len(caught) == 1
            assert str(caught[0]) == "WORKER_REQUEST_CANCELED"
            assert guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"

            guardian.restart(timeout=5.0)
            assert guardian.lifecycle == "READY"
            assert guardian.request({"value": f"after-{cycle}"}, timeout=2.0) == {
                "kind": "result",
                "value": f"after-{cycle}",
            }
    finally:
        guardian.close()


def test_stale_socket_recovery_vs_busy_mps_lock_refusal(tmp_path: Path, short_socket_dir: Path) -> None:
    lock_path = tmp_path / "mps.lock"
    sock_path = short_socket_dir / "controller.sock"
    marker_path = tmp_path / "constructed"
    release = _make_release()

    # Create a stale AF_UNIX socket file with no live listener.
    stale_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    stale_sock.bind(str(sock_path))
    stale_sock.close()
    assert sock_path.exists()

    # Controller refuses to clobber an existing socket path.
    with pytest.raises(FileExistsError, match="SOCKET_PATH_ALREADY_EXISTS"):
        PersonalModelController(sock_path, _FakeGuardian(), release)  # type: ignore[arg-type]

    # Case 1: MPS lock is held -> Guardian refuses before running worker_target.
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(GuardianError, match="WORKER_LOCK_BUSY"):
            WorkerGuardian(lock_path, _echo_worker, (str(marker_path),), startup_timeout=2.0)
        assert not marker_path.exists()
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)

    # Case 2: Lock is free and stale socket is unlinked -> clean recovery.
    sock_path.unlink()
    guardian = WorkerGuardian(lock_path, _echo_worker, (str(marker_path),), startup_timeout=5.0)
    controller = None
    try:
        controller = PersonalModelController(sock_path, guardian, release)
        assert guardian.lifecycle == "READY"
        assert marker_path.exists()
        assert sock_path.exists()
    finally:
        if controller is not None:
            controller.close()
        guardian.close()
    assert not sock_path.exists()

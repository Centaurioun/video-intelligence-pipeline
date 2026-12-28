import os
import fcntl
import multiprocessing
import time
from pathlib import Path

import pytest

from vip_fvs.personal_model_guardian import GuardianError, WorkerGuardian, _guardian_main


def guardian_lock_is_busy(path: Path) -> bool:
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _echo_worker(connection, marker_path: str, lifetime: float = 10.0):
    Path(marker_path).write_text("constructed")
    connection.send({"kind": "ready"})
    deadline = time.monotonic() + lifetime
    while time.monotonic() < deadline:
        if connection.poll(0.05):
            message = connection.recv()
            if message.get("kind") == "close":
                return
            connection.send({"kind": "result", "value": message.get("value")})


def _startup_wait_worker(connection, marker_path: str, continue_path: str):
    Path(marker_path).write_text("constructed")
    while not Path(continue_path).exists():
        time.sleep(0.01)
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return


def _short_lived_worker(connection, marker_path: str, lifetime: float = 0.8):
    Path(marker_path).write_text("constructed")
    connection.send({"kind": "ready"})
    time.sleep(lifetime)


def _orphan_until_release_worker(connection, marker_path: str, release_path: str):
    Path(marker_path).write_text("constructed")
    connection.send({"kind": "ready"})
    while not Path(release_path).exists():
        time.sleep(0.02)


def _crash_on_command_worker(connection, marker_path: str):
    Path(marker_path).write_text("constructed")
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        if message.get("kind") == "crash":
            os._exit(17)
        if message.get("kind") == "slow":
            time.sleep(1.0)
        connection.send({"kind": "result", "value": message.get("value")})


def _never_ready_worker(connection):
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return


def test_global_lock_is_held_before_worker_construction_and_released_after_reap(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    marker_path = tmp_path / "constructed"
    guardian = WorkerGuardian(lock_path, _echo_worker, (str(marker_path),))
    try:
        assert guardian.lifecycle == "READY"
        assert marker_path.read_text() == "constructed"
        assert guardian.request({"value": "hello"}, timeout=1) == {
            "kind": "result", "value": "hello",
        }
    finally:
        guardian.close()
    replacement = WorkerGuardian(lock_path, _echo_worker, (str(marker_path),))
    replacement.close()


def test_competing_guardian_refuses_busy_lock_before_construction(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    first_marker = tmp_path / "first"
    second_marker = tmp_path / "second"
    first = WorkerGuardian(lock_path, _echo_worker, (str(first_marker),))
    try:
        with pytest.raises(GuardianError, match="WORKER_LOCK_BUSY"):
            WorkerGuardian(lock_path, _echo_worker, (str(second_marker),), startup_timeout=2)
        assert first_marker.exists()
        assert not second_marker.exists()
    finally:
        first.close()


def test_guardian_loss_fails_closed_while_orphan_worker_holds_lock(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    orphan_marker = tmp_path / "orphan"
    release_path = tmp_path / "release-orphan"
    replacement_marker = tmp_path / "replacement"
    guardian = WorkerGuardian(lock_path, _orphan_until_release_worker,
                              (str(orphan_marker), str(release_path)))
    assert guardian.lifecycle == "READY"
    guardian._process.terminate()  # Generated fixture: this is the test-owned direct Guardian child.
    guardian._process.join(timeout=2)
    guardian._connection.close()
    try:
        assert orphan_marker.exists()
        with pytest.raises(GuardianError, match="WORKER_LOCK_BUSY"):
            WorkerGuardian(lock_path, _echo_worker, (str(replacement_marker),), startup_timeout=2)
        assert not replacement_marker.exists()
        release_path.touch()  # The generated orphan exits naturally; the test never signals its PID.
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if not guardian_lock_is_busy(lock_path):
                break
            time.sleep(0.02)
        assert not guardian_lock_is_busy(lock_path)
        replacement = WorkerGuardian(lock_path, _echo_worker, (str(replacement_marker),))
        replacement.close()
    finally:
        if guardian._process.is_alive():
            guardian._process.join(timeout=2)


def test_worker_crash_is_confirmed_before_explicit_restart_and_lock_handoff(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    marker_path = tmp_path / "worker-starts"
    guardian = WorkerGuardian(lock_path, _crash_on_command_worker, (str(marker_path),))
    try:
        with pytest.raises(GuardianError):
            guardian.request({"kind": "crash"}, timeout=2)
        guardian.restart(timeout=3)
        assert guardian.lifecycle == "READY"
        assert guardian.request({"value": "after-restart"}, timeout=1) == {
            "kind": "result", "value": "after-restart",
        }
    finally:
        guardian.close()


def test_controller_disconnect_causes_guardian_to_stop_and_reap_its_worker(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    marker_path = tmp_path / "worker"
    guardian = WorkerGuardian(lock_path, _echo_worker, (str(marker_path),))
    assert guardian.lifecycle == "READY"
    guardian._connection.close()  # Generated Controller-loss fixture.
    guardian._process.join(timeout=3)
    assert not guardian._process.is_alive()
    assert guardian._process.exitcode == 0


def test_controller_disconnect_during_startup_reaps_registered_worker(tmp_path):
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe(duplex=True)
    lock_path = tmp_path / "startup-disconnect.lock"
    marker_path, continue_path = tmp_path / "constructed", tmp_path / "continue"
    stop_event = context.Event()
    guardian = context.Process(
        target=_guardian_main,
        args=(child, str(lock_path), _startup_wait_worker,
              (str(marker_path), str(continue_path)), 3.0, 0.2,
              stop_event, None, 0.1),
        daemon=False,
    )
    guardian.start()
    child.close()
    try:
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not marker_path.exists():
            time.sleep(0.01)
        assert marker_path.exists()
        parent.close()
        continue_path.touch()
        guardian.join(4)
        assert not guardian.is_alive()
        assert guardian.exitcode == 0
        assert not guardian_lock_is_busy(lock_path)
    finally:
        if parent.closed is False:
            parent.close()
        if guardian.is_alive():
            guardian.terminate()
            guardian.join(2)


def test_request_timeout_reaps_worker_and_disables_requests_until_restart(tmp_path):
    lock_path = tmp_path / "global-worker.lock"
    marker_path = tmp_path / "worker-starts"
    guardian = WorkerGuardian(lock_path, _crash_on_command_worker, (str(marker_path),))
    try:
        with pytest.raises(GuardianError, match="WORKER_REQUEST_TIMEOUT"):
            guardian.request({"kind": "slow"}, timeout=0.05)
        assert guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"
        with pytest.raises(GuardianError, match="GUARDIAN_UNAVAILABLE"):
            guardian.request({"value": "must-not-be-replayed"}, timeout=1)
        guardian.restart(timeout=3)
        assert guardian.lifecycle == "READY"
        assert guardian.request({"value": "after-restart"}, timeout=1) == {
            "kind": "result", "value": "after-restart",
        }
    finally:
        guardian.close()


def test_startup_timeout_closes_pipe_and_reaps_guardian_and_worker(tmp_path):
    before = {child.pid for child in __import__("multiprocessing").active_children()}
    with pytest.raises(GuardianError, match="GUARDIAN_START_TIMEOUT") as caught:
        WorkerGuardian(tmp_path / "global-worker.lock", _never_ready_worker,
                       startup_timeout=0.1, termination_grace=0.1)
    cleanup = getattr(caught.value, "cleanup", None)
    if cleanup is not None:
        assert cleanup.wait(2)
    active_names = {child.name for child in __import__("multiprocessing").active_children()
                    if child.pid not in before}
    assert "vip-personal-model-guardian" not in active_names
    assert "vip-personal-model-worker" not in active_names


def _allocate_then_ready_worker(connection, marker_path: str, size: int):
    payload=bytearray(size)
    for index in range(0,size,4096): payload[index]=1
    Path(marker_path).write_text("allocated")
    connection.send({"kind":"ready"})
    while True:
        message=connection.recv()
        if message.get("kind")=="close": return
        connection.send({"kind":"result"})


def _hold_allocation(marker_path: str, size: int):
    payload = bytearray(size)
    for index in range(0, size, 4096):
        payload[index] = 1
    Path(marker_path).write_text("allocated")
    while True:
        time.sleep(.05)


def _allocate_on_request_worker(connection, marker_path: str, size: int):
    connection.send({"kind":"ready"})
    while True:
        message=connection.recv()
        if message.get("kind")=="close": return
        if message.get("kind") == "allocate":
            _hold_allocation(marker_path, size)
        connection.send({"kind":"result", "value":message.get("value")})


def _block_until_close_worker(connection, marker_path: str):
    Path(marker_path).write_text("started")
    connection.send({"kind":"ready"})
    while True:
        message=connection.recv()
        if message.get("kind")=="close": return


def _block_before_ready_worker(connection, marker_path: str):
    Path(marker_path).write_text("constructing")
    while True:
        time.sleep(.05)


def _close_channel_then_block_worker(connection, marker_path: str):
    Path(marker_path).write_text("started")
    connection.send({"kind": "ready"})
    connection.close()
    while True:
        time.sleep(.05)


def test_emergency_stop_token_during_construction_reaps_worker(tmp_path):
    from vip_fvs.personal_model_guardian import EmergencyStopToken
    token=EmergencyStopToken.create(); marker=tmp_path/"constructing"; result=[]
    def construct():
        try: WorkerGuardian(tmp_path/"construction.lock",_block_before_ready_worker,
                            (str(marker),),emergency_stop_token=token)
        except GuardianError as exc: result.append(str(exc))
    thread=__import__("threading").Thread(target=construct); thread.start()
    deadline=time.monotonic()+3
    while not marker.exists() and time.monotonic()<deadline: time.sleep(.01)
    assert marker.exists(); token.request_stop(); thread.join(3)
    assert not thread.is_alive()
    assert result==["EMERGENCY_STOPPED"]
    assert not guardian_lock_is_busy(tmp_path/"construction.lock")


def test_emergency_stop_token_during_inference_waits_for_worker_reap(tmp_path):
    from vip_fvs.personal_model_guardian import EmergencyStopToken
    token=EmergencyStopToken.create(); marker=tmp_path/"infer"; lock=tmp_path/"inference.lock"
    guardian=WorkerGuardian(lock,_block_until_close_worker,(str(marker),),emergency_stop_token=token)
    errors=[]
    request_thread=__import__("threading").Thread(target=lambda: _capture_guardian_error(
        errors,guardian.request,{"kind":"block"},timeout=10))
    request_thread.start(); time.sleep(.05)
    guardian.emergency_stop(timeout=3)
    request_thread.join(3)
    assert not request_thread.is_alive()
    assert errors and errors[0] in {"EMERGENCY_STOPPED","GUARDIAN_UNAVAILABLE"}
    assert not guardian.guardian_alive
    assert not guardian_lock_is_busy(lock)


def test_emergency_stop_token_while_idle_reaps_worker(tmp_path):
    from vip_fvs.personal_model_guardian import EmergencyStopToken
    token=EmergencyStopToken.create(); marker=tmp_path/"idle"; lock=tmp_path/"idle.lock"
    guardian=WorkerGuardian(lock,_block_until_close_worker,(str(marker),),emergency_stop_token=token)
    assert guardian.lifecycle == "READY"
    assert marker.exists()
    guardian.emergency_stop(timeout=3)
    assert not guardian.guardian_alive
    assert not guardian_lock_is_busy(lock)


def test_broken_worker_channel_terminates_and_reaps_live_worker_without_replay(tmp_path):
    marker=tmp_path/"broken-channel"; lock=tmp_path/"broken-channel.lock"
    guardian=WorkerGuardian(lock,_close_channel_then_block_worker,(str(marker),))
    try:
        assert marker.exists()
        with pytest.raises(GuardianError,match="WORKER_UNAVAILABLE"):
            guardian.request({"kind":"one-shot"},timeout=2)
        assert guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"
        assert not guardian_lock_is_busy(lock)
    finally:
        guardian.emergency_stop(timeout=3)


def _capture_guardian_error(errors,call,*args,**kwargs):
    try: call(*args,**kwargs)
    except GuardianError as exc: errors.append(str(exc))


def test_rss_threshold_during_construction_terminates_and_reaps_worker(tmp_path):
    marker=tmp_path/"rss-construction"; lock=tmp_path/"rss-construction.lock"
    with pytest.raises(GuardianError,match="WORKER_RSS_THRESHOLD_EXCEEDED"):
        # Leave room for the spawned test interpreter before the allocation.
        # The separate 1-byte test covers refusal before constructor permission.
        WorkerGuardian(lock,_allocate_then_ready_worker,(str(marker),192*1024*1024),
                       startup_timeout=8,max_rss_bytes=128*1024*1024,rss_sample_interval=.02)
    assert marker.exists()
    assert not guardian_lock_is_busy(lock)


def test_rss_threshold_during_inference_terminates_worker_without_replay(tmp_path):
    marker=tmp_path/"rss-inference"; lock=tmp_path/"rss-inference.lock"
    guardian=WorkerGuardian(lock,_allocate_on_request_worker,(str(marker),192*1024*1024),
                            max_rss_bytes=128*1024*1024,rss_sample_interval=.02)
    try:
        with pytest.raises(GuardianError,match="WORKER_RSS_THRESHOLD_EXCEEDED"):
            guardian.request({"kind":"allocate"},timeout=8)
        assert marker.exists()
        assert guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"
        assert not guardian_lock_is_busy(lock)
        with pytest.raises(GuardianError, match="GUARDIAN_UNAVAILABLE"):
            guardian.request({"value":"must-not-be-replayed"}, timeout=1)
        guardian.restart(timeout=3)
        assert guardian.lifecycle == "READY"
        assert guardian.request({"value":"after-explicit-restart"}, timeout=1) == {
            "kind":"result", "value":"after-explicit-restart",
        }
    finally:
        if guardian.guardian_alive: guardian.close()


@pytest.mark.parametrize("permission", ["allow", "disconnect", "wrong", "stopped", "expired"])
def test_constructor_requires_live_permission(tmp_path, permission):
    from vip_fvs.personal_model_guardian import _worker_entry
    from threading import Event
    constructed = []
    stop = Event()

    class Channel:
        def send(self, message):
            self.challenge = message
        def poll(self, timeout):
            assert not constructed
            return True
        def recv(self):
            if permission == "disconnect":
                raise EOFError
            if permission == "stopped":
                stop.set()
            return {"kind": "construct", "nonce": "bad" if permission == "wrong" else self.challenge["nonce"]}
        def close(self):
            pass

    channel = Channel()
    deadline = time.monotonic() + (-1 if permission == "expired" else 2)
    _worker_entry(channel, str(tmp_path / "lock"), lambda c: constructed.append(True), (), stop, deadline)
    assert constructed == ([True] if permission == "allow" else [])


def test_no_construction_when_initial_rss_excessive(tmp_path):
    marker = tmp_path / "constructed"
    with pytest.raises(GuardianError, match="WORKER_RSS_THRESHOLD_EXCEEDED"):
        WorkerGuardian(tmp_path / "lock", _echo_worker, (str(marker),), max_rss_bytes=1)
    assert not marker.exists()


def test_rapid_generated_handoffs(tmp_path):
    lock = tmp_path / "lock"
    for i in range(20):
        marker = tmp_path / str(i)
        guardian = WorkerGuardian(lock, _echo_worker, (str(marker),), max_rss_bytes=256*1024**2)
        try:
            assert marker.exists() and guardian_lock_is_busy(lock)
            assert guardian.request({"value": i}, timeout=2)["value"] == i
        finally:
            guardian.close()
        assert not guardian_lock_is_busy(lock)


def test_receive_discards_stale_seq_reply_and_skips_progress_frames():
    from collections import deque

    class FakeConn:
        def __init__(self, items):
            self._items = deque(items)
        def poll(self, timeout):
            return bool(self._items)
        def recv(self):
            return self._items.popleft()

    g = WorkerGuardian.__new__(WorkerGuardian)
    g._state = "READY"
    g._failed = False
    g._connection = FakeConn([
        {"kind": "starting", "seq": None},
        {"kind": "lock_acquired", "seq": None},
        {"kind": "constructing", "seq": None},
        {"kind": "result", "value": "stale", "seq": 1},
        {"kind": "worker_exited", "exitcode": -9, "seq": None},
        {"kind": "result", "value": "fresh", "seq": 2},
    ])
    resp = g._receive(1.0, expected_seq=2)
    assert resp == {"kind": "result", "value": "fresh", "seq": 2}
    assert g._state == "FAILED_WORKER_UNAVAILABLE"


def test_restart_drains_unsolicited_worker_exited_and_progress_frames():
    import threading
    from collections import deque

    class FakeConn:
        def __init__(self, stale_items, reply_items):
            self._stale = deque(stale_items)
            self._replies = deque(reply_items)
            self.sent = []
        def poll(self, timeout):
            if timeout == 0:
                return bool(self._stale)
            return bool(self._stale or self._replies)
        def recv(self):
            if self._stale:
                return self._stale.popleft()
            return self._replies.popleft()
        def send(self, msg):
            self.sent.append(msg)

    g = WorkerGuardian.__new__(WorkerGuardian)
    g._closed = False
    g._failed = False
    g._state = "FAILED_WORKER_UNAVAILABLE"
    g._seq = 5
    g._operation_lock = threading.Lock()
    g._connection = FakeConn(
        stale_items=[
            {"kind": "worker_exited", "exitcode": 1, "seq": None},
            {"kind": "result", "value": "stale", "seq": 5},
        ],
        reply_items=[
            {"kind": "worker_exited", "exitcode": 1, "seq": None},
            {"kind": "starting", "seq": None},
            {"kind": "result", "value": "stale", "seq": 5},
            {"kind": "ready", "seq": 6},
        ],
    )
    g.restart(timeout=1.0)
    assert g._state == "READY"
    assert g._connection.sent == [{"kind": "restart", "seq": 6}]


def test_abort_active_pipe_cancels_in_flight_request_after_worker_exit(tmp_path):
    import threading
    lock = tmp_path / "abort.lock"
    marker = tmp_path / "abort-worker"
    guardian = WorkerGuardian(lock, _block_until_close_worker, (str(marker),))
    errors = []
    req_id = "req-abort-1"

    def run_req():
        try:
            guardian.request({"request_id": req_id, "kind": "block"}, timeout=10.0)
        except GuardianError as exc:
            errors.append(str(exc))

    try:
        t = threading.Thread(target=run_req)
        t.start()
        deadline = time.monotonic() + 2.0
        aborted = False
        while time.monotonic() < deadline:
            if guardian.abort_active(req_id):
                aborted = True
                break
            time.sleep(0.01)
        assert aborted
        t.join(5.0)
        assert not t.is_alive()
        assert errors == ["WORKER_REQUEST_CANCELED"]
        assert guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"
        assert not guardian_lock_is_busy(lock)
        assert not guardian.abort_active(req_id)
    finally:
        if guardian.guardian_alive:
            guardian.close()

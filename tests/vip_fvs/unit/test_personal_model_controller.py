import os
import socket
import secrets
import stat
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from vip_fvs.personal_model_controller import FairRequestScheduler, PersonalModelController
from vip_fvs.personal_model_ipc import (
    LifecycleState, Operation, ReleaseIdentity, Request, ResponseStatus,
    encode_frame, decode_frame, read_frame,
)


RELEASE = ReleaseIdentity("model-v1", "rev-1", "a" * 64)


def _single_owner_worker(connection, marker_path):
    Path(marker_path).write_text("ready")
    connection.send({"kind":"ready"})
    while True:
        command=connection.recv()
        if command.get("kind")=="close":
            return
        connection.send({"kind":"result","result":{"vectors":[[1.0] for _ in command.get("texts",())]}})


def _orphan_until_release_worker(connection, active_path, release_path, pid_path):
    Path(pid_path).write_text(str(__import__("os").getpid()))
    connection.send({"kind":"ready"})
    while True:
        command=connection.recv()
        if command.get("kind")=="close":
            return
        Path(active_path).touch()
        while not Path(release_path).exists():
            time.sleep(.01)
        connection.send({"kind":"result","result":{"vectors":[[1.0] for _ in command.get("texts",())]}})


def request(client, *, timeout=5, operation=Operation.EMBED_TEXTS, text="x", release=RELEASE,
            target=None, cancellation_capability=None, request_id=None):
    capability = cancellation_capability or secrets.token_hex(32)
    return Request(request_id or str(uuid.uuid4()), client, release, operation,
                   time.monotonic_ns() + int(timeout * 1e9),
                   (text,) if operation is Operation.EMBED_TEXTS else (), target, capability)


class FakeGuardian:
    guardian_alive = True
    lifecycle = "READY"
    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()
        self.calls = []
    def request(self, message, *, timeout):
        self.calls.append((message["client_id"], message["texts"][0], timeout))
        if message["texts"][0] == "block":
            self.entered.set()
            assert self.release.wait(timeout)
        return {"kind":"result", "value":message["texts"][0]}


def result_box():
    items=[]; lock=threading.Lock()
    def add(value):
        with lock: items.append(value)
    return items, add


def test_fair_round_robin_order_across_busy_clients():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian, RELEASE, queue_limit_per_client=4)
    got,add=result_box()
    try:
        first=request("desktop",text="block"); scheduler.submit(first,add)
        assert guardian.entered.wait(2)
        for c,t in [("desktop","d2"),("desktop","d3"),("mcp","m1")]:
            scheduler.submit(request(c,text=t),add)
        guardian.release.set()
        deadline=time.monotonic()+3
        while len(got)<4 and time.monotonic()<deadline: time.sleep(.01)
        assert [call[0:2] for call in guardian.calls] == [
            ("desktop","block"),("desktop","d2"),("mcp","m1"),("desktop","d3")]
        assert len(got)==4
    finally:
        guardian.release.set(); scheduler.close()


def test_queue_is_bounded_per_client_and_refuses_overflow():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE,queue_limit_per_client=1)
    got,add=result_box()
    try:
        scheduler.submit(request("a",text="block"),add); assert guardian.entered.wait(2)
        accepted=request("a",text="queued"); overflow=request("a",text="overflow")
        assert scheduler.submit(accepted,add)
        assert not scheduler.submit(overflow,add)
        assert got[-1].error_code=="QUEUE_FULL"
        guardian.release.set()
    finally: guardian.release.set(); scheduler.close()


def test_queued_cancellation_is_terminal_and_never_dispatched():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE,queue_limit_per_client=3)
    got,add=result_box()
    try:
        scheduler.submit(request("a",text="block"),add); assert guardian.entered.wait(2)
        queued=request("b",text="cancel-me"); scheduler.submit(queued,add)
        cancel=request("b",operation=Operation.CANCEL,target=queued.request_id,
                       cancellation_capability=queued.cancellation_capability)
        scheduler.submit(cancel,add)
        guardian.release.set(); deadline=time.monotonic()+2
        while len(got)<2 and time.monotonic()<deadline: time.sleep(.01)
        assert any(r.request_id==queued.request_id and r.error_code=="CANCELED" for r in got)
        assert all(call[1]!="cancel-me" for call in guardian.calls)
    finally: guardian.release.set(); scheduler.close()


def test_expired_queued_request_is_not_dispatched():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE,queue_limit_per_client=3)
    got,add=result_box()
    try:
        scheduler.submit(request("a",text="block"),add); assert guardian.entered.wait(2)
        expired=request("b",timeout=.03,text="expired"); scheduler.submit(expired,add)
        time.sleep(.06); guardian.release.set(); deadline=time.monotonic()+2
        while len(got)<2 and time.monotonic()<deadline: time.sleep(.01)
        assert any(r.request_id==expired.request_id and r.error_code=="DEADLINE_EXCEEDED" for r in got)
        assert all(call[1]!="expired" for call in guardian.calls)
    finally: guardian.release.set(); scheduler.close()


def test_active_cancel_returns_terminal_response_and_suppresses_result_without_replay():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE)
    got,add=result_box()
    try:
        active=request("a",text="block"); scheduler.submit(active,add); assert guardian.entered.wait(2)
        cancel=request("a",operation=Operation.CANCEL,target=active.request_id,
                       cancellation_capability=active.cancellation_capability)
        scheduler.submit(cancel,add)
        assert any(r.request_id==active.request_id and r.error_code=="CANCELED" for r in got)
        assert any(r.request_id==cancel.request_id and r.status is ResponseStatus.OK for r in got)
        repeated=request("a",operation=Operation.CANCEL,target=active.request_id,
                         cancellation_capability=active.cancellation_capability)
        assert not scheduler.submit(repeated,add)
        assert any(r.request_id==repeated.request_id and r.error_code=="CANCEL_TARGET_NOT_FOUND" for r in got)
        guardian.release.set(); time.sleep(.05)
        assert len([r for r in got if r.request_id==active.request_id])==1
        assert len(guardian.calls)==1
    finally: guardian.release.set(); scheduler.close()


def test_release_mismatch_refuses_and_health_is_correlated():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE)
    got,add=result_box()
    try:
        bad=request("a",operation=Operation.HEALTH,release=ReleaseIdentity("other","r","b"*64))
        assert not scheduler.submit(bad,add)
        assert got[-1].error_code=="RELEASE_MISMATCH"
        health=request("a",operation=Operation.HEALTH); scheduler.submit(health,add)
        deadline=time.monotonic()+2
        while len(got)<2 and time.monotonic()<deadline: time.sleep(.01)
        assert got[-1].request_id==health.request_id and got[-1].status is ResponseStatus.OK
        assert got[-1].lifecycle is LifecycleState.READY
        assert not guardian.calls
    finally: scheduler.close()


def test_disconnect_suppresses_active_response():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE)
    got,add=result_box()
    try:
        active=request("mcp",text="block"); scheduler.submit(active,add); assert guardian.entered.wait(2)
        scheduler.disconnect("mcp"); guardian.release.set(); time.sleep(.05)
        assert not got
        assert len(guardian.calls)==1
    finally: guardian.release.set(); scheduler.close()


def test_connection_disconnect_cancels_only_that_connection_for_same_logical_client():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE)
    got,add=result_box()
    try:
        active=request("desktop-process",text="block")
        assert scheduler.submit(active,add,connection_id="desktop-socket-a")
        assert guardian.entered.wait(2)
        sibling=request("desktop-process",text="sibling")
        assert scheduler.submit(sibling,add,connection_id="desktop-socket-b")
        scheduler.disconnect("desktop-process",connection_id="desktop-socket-a")
        guardian.release.set()
        deadline=time.monotonic()+2
        while not any(r.request_id==sibling.request_id for r in got) and time.monotonic()<deadline:
            time.sleep(.01)
        assert any(r.request_id==sibling.request_id and r.status is ResponseStatus.OK for r in got)
        assert not any(r.request_id==active.request_id and r.status is ResponseStatus.OK for r in got)
        assert [call[1] for call in guardian.calls]==["block","sibling"]
    finally: guardian.release.set(); scheduler.close()


@pytest.fixture
def short_socket_dir(tmp_path: Path):
    if len(str(tmp_path / "simultaneous-owner.sock").encode("utf-8")) <= 95:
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


def test_unix_endpoint_serves_independent_request_and_refuses_second_owner(short_socket_dir):
    guardian=FakeGuardian(); path=short_socket_dir/"controller.sock"
    controller=PersonalModelController(path,guardian,RELEASE)
    try:
        assert path.exists()
        try: PersonalModelController(path,guardian,RELEASE)
        except FileExistsError: pass
        else: assert False, "must not replace existing endpoint"
        client=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); client.connect(str(path))
        req=request("desktop",text="wire")
        client.sendall(encode_frame(req.to_wire()))
        response=read_frame(client,timeout=2)
        assert response["request_id"]==req.request_id
        assert response["status"]=="OK"
        assert decode_frame(encode_frame({"protocol_version":2,"kind":"probe"}))["kind"]=="probe"
        client.close()
    finally: controller.close()
    assert not path.exists()


def test_simultaneous_controller_startup_on_one_endpoint_admits_exactly_one_owner(short_socket_dir):
    from vip_fvs.personal_model_guardian import WorkerGuardian

    path=short_socket_dir/"simultaneous-owner.sock"
    marker=short_socket_dir/"worker.pid"
    guardian=WorkerGuardian(short_socket_dir/"one-owner.lock",_single_owner_worker,(str(marker),))
    barrier=threading.Barrier(3)
    def start_controller():
        barrier.wait(timeout=2)
        try:
            return PersonalModelController(path,guardian,RELEASE)
        except OSError:
            return None

    controllers=[]
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(start_controller) for _ in range(2)]
            barrier.wait(timeout=2)
            controllers=[future.result(timeout=3) for future in futures]
        winners=[controller for controller in controllers if controller is not None]
        assert len(winners)==1
        assert path.exists()
        assert guardian.lifecycle=="READY"
        assert marker.exists()

        client=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); client.connect(str(path))
        req=request("desktop",text="single-owner")
        client.sendall(encode_frame(req.to_wire()))
        response=read_frame(client,timeout=2)
        assert response["request_id"]==req.request_id
        assert response["status"]=="OK"
        client.close()
    finally:
        for controller in controllers:
            if controller is not None:
                controller.close()
        guardian.close()


def test_guardian_loss_during_shared_request_fails_closed_until_orphan_releases_lock(tmp_path, short_socket_dir):
    import os
    from concurrent.futures import ThreadPoolExecutor
    from vip_fvs.personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError
    from vip_fvs.personal_model_guardian import GuardianError, WorkerGuardian

    def lock_is_busy():
        import fcntl
        fd=os.open(lock,os.O_CREAT|os.O_RDWR,0o600)
        try:
            try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: return True
            fcntl.flock(fd,fcntl.LOCK_UN)
            return False
        finally: os.close(fd)

    lock=tmp_path/"guardian-loss.lock"
    active=tmp_path/"inference-active"
    release=tmp_path/"release-orphan"
    pid_path=tmp_path/"worker.pid"
    socket_path=short_socket_dir/"guardian-loss.sock"
    guardian=WorkerGuardian(lock,_orphan_until_release_worker,
                            (str(active),str(release),str(pid_path)))
    controller=None
    client=None
    worker_pid=None
    try:
        controller=PersonalModelController(socket_path,guardian,RELEASE)
        client=PersonalModelExecutionClient(socket_path,RELEASE,client_id="desktop")
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(client.embed_texts,("generated-block",),timeout=5)
            deadline=time.monotonic()+3
            while not active.exists() and time.monotonic()<deadline:
                time.sleep(.01)
            assert active.exists()
            worker_pid=int(pid_path.read_text())

            # The fixture kills only its test-owned Guardian process. Its direct
            # worker remains alive and retains the lock until released below.
            guardian._process.terminate(); guardian._process.join(timeout=2)
            assert not guardian._process.is_alive()
            guardian._connection.close()

            with pytest.raises(PersonalModelExecutionError) as failure:
                future.result(timeout=3)
            assert failure.value.code=="GUARDIAN_UNAVAILABLE"
            with pytest.raises(PersonalModelExecutionError, match="GUARDIAN_UNAVAILABLE"):
                client._exchange(Operation.HEALTH, (), timeout=1)
            assert os.kill(worker_pid,0) is None
            assert lock_is_busy()
            with pytest.raises(GuardianError,match="WORKER_LOCK_BUSY"):
                WorkerGuardian(lock,_single_owner_worker,(str(tmp_path/"replacement.pid"),),
                               startup_timeout=2)
            assert not (tmp_path/"replacement.pid").exists()

            # Supported generated-fixture recovery: allow the orphaned worker
            # to notice its closed Guardian pipe, exit naturally and release the
            # OS lock. No replacement is admitted before this observation.
            release.touch()
            deadline=time.monotonic()+3
            while time.monotonic()<deadline and lock_is_busy():
                time.sleep(.02)
            assert not lock_is_busy()
            with pytest.raises(PersonalModelExecutionError) as unavailable:
                client.embed_texts(("must-not-run",),timeout=1)
            assert unavailable.value.code=="GUARDIAN_UNAVAILABLE"
            replacement = WorkerGuardian(lock, _single_owner_worker, (str(tmp_path / "recovered.pid"),))
            try:
                result = replacement.request({"kind": "request", "texts": ["fresh"]}, timeout=2)
                assert result["result"]["vectors"] == [[1.0]]
            finally:
                replacement.close()
    finally:
        release.touch()
        if client is not None:
            client.close()
        if controller is not None:
            controller.close()
        guardian.close()


def test_unix_disconnect_is_scoped_to_socket_not_shared_client_id(short_socket_dir):
    guardian=FakeGuardian(); path=short_socket_dir/"shared-client.sock"
    controller=PersonalModelController(path,guardian,RELEASE)
    first=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    sibling=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    try:
        first.connect(str(path)); sibling.connect(str(path))
        first_request=request("desktop-process",text="block")
        sibling_request=request("desktop-process",text="sibling")
        first.sendall(encode_frame(first_request.to_wire()))
        assert guardian.entered.wait(2)
        sibling.sendall(encode_frame(sibling_request.to_wire()))
        time.sleep(.05)
        first.close()
        guardian.release.set()
        response=read_frame(sibling,timeout=2)
        assert response["request_id"]==sibling_request.request_id
        assert response["status"]=="OK"
        assert [call[1] for call in guardian.calls]==["block","sibling"]
    finally:
        guardian.release.set()
        first.close(); sibling.close(); controller.close()


def test_unix_same_client_id_cross_socket_cancel_requires_request_capability(short_socket_dir):
    guardian=FakeGuardian(); path=short_socket_dir/"cancel-capability.sock"
    controller=PersonalModelController(path,guardian,RELEASE)
    owner=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    other=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    try:
        owner.connect(str(path)); other.connect(str(path))
        active=request("shared-client",text="block")
        owner.sendall(encode_frame(active.to_wire()))
        assert guardian.entered.wait(2)

        unauthorized=request("shared-client",operation=Operation.CANCEL,target=active.request_id,
                             cancellation_capability=secrets.token_hex(32))
        other.sendall(encode_frame(unauthorized.to_wire()))
        refusal=read_frame(other,timeout=2)
        assert refusal["request_id"]==unauthorized.request_id
        assert refusal["status"]=="REFUSED"
        assert refusal["error_code"]=="CANCEL_TARGET_NOT_FOUND"

        authorized=request("shared-client",operation=Operation.CANCEL,target=active.request_id,
                           cancellation_capability=active.cancellation_capability)
        other.sendall(encode_frame(authorized.to_wire()))
        active_result=read_frame(owner,timeout=2)
        cancel_result=read_frame(other,timeout=2)
        assert active_result["request_id"]==active.request_id
        assert active_result["error_code"]=="CANCELED"
        assert cancel_result["request_id"]==authorized.request_id
        assert cancel_result["status"]=="OK"
        guardian.release.set()
        assert [call[1] for call in guardian.calls]==["block"]
    finally:
        guardian.release.set(); owner.close(); other.close(); controller.close()


def test_shutdown_returns_terminal_disposition_for_queued_requests():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE,queue_limit_per_client=2)
    got,add=result_box()
    first=request("a",text="block"); scheduler.submit(first,add); assert guardian.entered.wait(2)
    queued=request("b",text="pending"); scheduler.submit(queued,add)
    closer=threading.Thread(target=scheduler.close); closer.start()
    deadline=time.monotonic()+2
    while not any(r.request_id==queued.request_id for r in got) and time.monotonic()<deadline: time.sleep(.01)
    assert any(r.request_id==queued.request_id and r.error_code=="CONTROLLER_DRAINING" for r in got)
    guardian.release.set(); closer.join(2); assert not closer.is_alive()


def test_cancel_missing_target_has_correlated_refusal():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE); got,add=result_box()
    try:
        cancel=request("desktop",operation=Operation.CANCEL,target=str(uuid.uuid4()))
        assert not scheduler.submit(cancel,add)
        assert got[-1].request_id==cancel.request_id
        assert got[-1].error_code=="CANCEL_TARGET_NOT_FOUND"
    finally: scheduler.close()


def test_bind_success_then_listen_failure_removes_only_created_socket(short_socket_dir,monkeypatch):
    import vip_fvs.personal_model_controller as module
    original=module.socket.socket
    class ListenFailureSocket:
        def __init__(self,*args,**kwargs): self.inner=original(*args,**kwargs); self.bound=False
        def bind(self,path): self.inner.bind(path); self.bound=True
        def listen(self,*args,**kwargs): raise OSError("injected listen failure")
        def close(self): self.inner.close()
        def __getattr__(self,name): return getattr(self.inner,name)
    monkeypatch.setattr(module.socket,"socket",ListenFailureSocket)
    path=short_socket_dir/"failed.sock"
    try: PersonalModelController(path,FakeGuardian(),RELEASE)
    except OSError: pass
    else: assert False,"injected listen failure should propagate"
    assert not path.exists()


def test_shutdown_timeout_still_unblocks_idle_client_and_removes_endpoint(short_socket_dir):
    guardian=FakeGuardian(); path=short_socket_dir/"shutdown.sock"
    controller=PersonalModelController(path,guardian,RELEASE)
    client=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); client.connect(str(path))
    req=request("desktop",text="block"); client.sendall(encode_frame(req.to_wire()))
    assert guardian.entered.wait(2)
    try:
        controller.close(timeout=.02)
        assert False,"active Guardian call should exceed the short shutdown join"
    except TimeoutError as exc:
        assert str(exc)=="CONTROLLER_DISPATCHER_UNCONFIRMED"
    assert not path.exists()
    client.settimeout(1)
    assert client.recv(1)==b""
    guardian.release.set(); client.close()


def test_cancel_with_mismatched_release_cannot_cancel_client_request():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE); got,add=result_box()
    try:
        active=request("desktop",text="block"); scheduler.submit(active,add); assert guardian.entered.wait(2)
        wrong=ReleaseIdentity("other","rev-x","b"*64)
        cancel=request("desktop",operation=Operation.CANCEL,target=active.request_id,release=wrong,
                       cancellation_capability=active.cancellation_capability)
        assert not scheduler.submit(cancel,add)
        refusal=next(r for r in got if r.request_id==cancel.request_id)
        assert refusal.error_code=="RELEASE_MISMATCH"
        assert not any(r.request_id==active.request_id and r.error_code=="CANCELED" for r in got)
        guardian.release.set()
    finally: guardian.release.set(); scheduler.close()


def test_same_client_id_without_capability_cannot_cancel_active_request():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE); got,add=result_box()
    try:
        active=request("shared-client",text="block")
        scheduler.submit(active,add,connection_id="owner-socket")
        assert guardian.entered.wait(2)
        attacker=request("shared-client",operation=Operation.CANCEL,target=active.request_id,
                         cancellation_capability=secrets.token_hex(32))
        assert not scheduler.submit(attacker,add,connection_id="other-socket")
        assert any(r.request_id==attacker.request_id and r.error_code=="CANCEL_TARGET_NOT_FOUND" for r in got)
        assert not any(r.request_id==active.request_id and r.error_code=="CANCELED" for r in got)
        guardian.release.set()
        deadline=time.monotonic()+2
        while not any(r.request_id==active.request_id for r in got) and time.monotonic()<deadline:
            time.sleep(.01)
        assert any(r.request_id==active.request_id and r.status is ResponseStatus.OK for r in got)
    finally: guardian.release.set(); scheduler.close()


def test_duplicate_submission_cannot_replace_original_cancellation_capability():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE); got,add=result_box()
    try:
        active=request("shared-client",text="block")
        scheduler.submit(active,add,connection_id="owner-socket")
        assert guardian.entered.wait(2)
        duplicate=request("shared-client",text="replacement",request_id=active.request_id,
                          cancellation_capability=secrets.token_hex(32))
        assert not scheduler.submit(duplicate,add,connection_id="other-socket")
        cancel=request("shared-client",operation=Operation.CANCEL,target=active.request_id,
                       cancellation_capability=active.cancellation_capability)
        assert scheduler.submit(cancel,add,connection_id="owner-socket")
        assert any(r.request_id==active.request_id and r.error_code=="CANCELED" for r in got)
    finally: guardian.release.set(); scheduler.close()


def test_stale_capability_cannot_cancel_reused_request_identity():
    guardian=FakeGuardian(); scheduler=FairRequestScheduler(guardian,RELEASE); got,add=result_box()
    request_id=str(uuid.uuid4())
    try:
        first=request("same-client",text="completed",request_id=request_id)
        assert scheduler.submit(first,add)
        deadline=time.monotonic()+2
        while not any(response.request_id==request_id for response in got) and time.monotonic()<deadline:
            time.sleep(.01)
        assert any(response.request_id==request_id and response.status is ResponseStatus.OK for response in got)

        second=request("same-client",text="block",request_id=request_id)
        assert second.cancellation_capability != first.cancellation_capability
        assert scheduler.submit(second,add)
        assert guardian.entered.wait(2)

        stale=request("same-client",operation=Operation.CANCEL,target=request_id,
                      cancellation_capability=first.cancellation_capability)
        assert not scheduler.submit(stale,add)
        assert not any(response.request_id==request_id and response.error_code=="CANCELED" for response in got)

        valid=request("same-client",operation=Operation.CANCEL,target=request_id,
                      cancellation_capability=second.cancellation_capability)
        assert scheduler.submit(valid,add)
        assert any(response.request_id==request_id and response.error_code=="CANCELED" for response in got)
    finally: guardian.release.set(); scheduler.close()


def test_controller_restart_does_not_restore_stale_request_cancellation_authority():
    guardian=FakeGuardian(); request_id=str(uuid.uuid4()); got,add=result_box()
    first_scheduler=FairRequestScheduler(guardian,RELEASE)
    first=request("restart-client",text="completed",request_id=request_id)
    assert first_scheduler.submit(first,add)
    deadline=time.monotonic()+2
    while not any(response.request_id==request_id for response in got) and time.monotonic()<deadline:
        time.sleep(.01)
    assert any(response.request_id==request_id and response.status is ResponseStatus.OK for response in got)
    first_scheduler.close()

    restarted=FairRequestScheduler(guardian,RELEASE); got2,add2=result_box()
    try:
        active=request("restart-client",text="block",request_id=request_id)
        assert active.cancellation_capability != first.cancellation_capability
        assert restarted.submit(active,add2)
        assert guardian.entered.wait(2)
        stale=request("restart-client",operation=Operation.CANCEL,target=request_id,
                      cancellation_capability=first.cancellation_capability)
        assert not restarted.submit(stale,add2)
        assert not any(response.request_id==request_id and response.error_code=="CANCELED" for response in got2)
        valid=request("restart-client",operation=Operation.CANCEL,target=request_id,
                      cancellation_capability=active.cancellation_capability)
        assert restarted.submit(valid,add2)
        assert any(response.request_id==request_id and response.error_code=="CANCELED" for response in got2)
    finally: guardian.release.set(); restarted.close()


def test_controller_close_preserves_replaced_endpoint(short_socket_dir):
    path = short_socket_dir / "owner.sock"
    controller = PersonalModelController(path, FakeGuardian(), RELEASE)
    path.rename(short_socket_dir / "old.sock")
    path.write_bytes(b"replacement")
    controller.close()
    assert path.read_bytes() == b"replacement"


def test_finished_connection_threads_are_released(short_socket_dir):
    path = short_socket_dir / "owner.sock"
    controller = PersonalModelController(path, FakeGuardian(), RELEASE)
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(str(path))
            client.sendall(encode_frame(request("short").to_wire()))
            read_frame(client, timeout=2)
        deadline = time.monotonic() + 1
        while controller._clients and time.monotonic() < deadline:
            time.sleep(.01)
        assert not controller._clients
    finally:
        controller.close()


def test_expired_peer_disconnect_does_not_stop_other_clients():
    guardian = FakeGuardian()
    scheduler = FairRequestScheduler(guardian, RELEASE)
    delivered = threading.Event()

    def gone(response):
        raise BrokenPipeError

    try:
        scheduler.submit(request("first", text="block"), lambda _: None)
        assert guardian.entered.wait(2)
        scheduler.submit(request("gone", timeout=.01), gone)
        scheduler.submit(request("last"), lambda _: delivered.set())
        time.sleep(.03)
        guardian.release.set()
        assert delivered.wait(1)
    finally:
        guardian.release.set()
        scheduler.close()


def test_production_queue_pressure_across_clients_and_cancel():
    release = ReleaseIdentity("personal-rgb-v1-test", "test", "a" * 64)
    guardian = FakeGuardian()
    scheduler = FairRequestScheduler(guardian, release, queue_limit_per_client=8)
    got, add = result_box()
    try:
        first = request("a", text="block", release=release)
        assert scheduler.submit(first, add)
        assert guardian.entered.wait(2)
        for client in ("b", "c", "d"):
            queued = request(client, release=release)
            assert scheduler.submit(queued, add)
        assert not scheduler.submit(request("e", release=release), add)
        assert got[-1].error_code == "QUEUE_FULL"
        assert scheduler.cancel("d", queued.request_id, queued.cancellation_capability, release)
        assert scheduler.submit(request("e", release=release), add)
    finally:
        guardian.release.set()
        scheduler.close()


def test_atomic_socket_publication_and_second_owner_refusal(short_socket_dir):
    import stat
    path = short_socket_dir / "atomic.sock"
    guardian = FakeGuardian()
    controller = PersonalModelController(path, guardian, RELEASE)
    try:
        assert path.exists()
        assert stat.S_IMODE(path.lstat().st_mode) == 0o600
        leftovers = [p.name for p in short_socket_dir.iterdir() if p.name.startswith(".o")]
        assert leftovers == []
        with pytest.raises(FileExistsError, match="SOCKET_PATH_ALREADY_EXISTS"):
            PersonalModelController(path, guardian, RELEASE)
    finally:
        controller.close()
    assert not path.exists()


def test_controller_publishes_endpoint_near_103b_limit_via_private_short_tmp_sock(short_socket_dir):
    # Create a nested 0o700 directory so `parent / ".oXXXX"` exceeds 103 bytes
    # while `socket_path` itself stays <= 103 bytes for AF_UNIX connect.
    parent = short_socket_dir
    pad_len = max(1, 97 - len(str(parent).encode("utf-8")) - 1)
    nested = parent / ("d" * pad_len)
    nested.mkdir(mode=0o700)
    path = nested / "s"
    assert len(str(path).encode("utf-8")) <= 103
    assert len(str(nested / ".o1234").encode("utf-8")) > 103

    controller = PersonalModelController(path, FakeGuardian(), RELEASE)
    try:
        assert path.exists()
        assert stat.S_IMODE(path.lstat().st_mode) == 0o600
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(str(path))
            req = request("desktop", text="near-limit")
            client.sendall(encode_frame(req.to_wire()))
            resp = read_frame(client, timeout=2)
            assert resp["request_id"] == req.request_id
            assert resp["status"] == "OK"
    finally:
        controller.close()
    assert not path.exists()


def test_controller_raises_socket_tmp_path_too_long_on_exdev_fallback(short_socket_dir, monkeypatch):
    import errno
    import vip_fvs.personal_model_controller as module

    parent = short_socket_dir
    pad_len = max(1, 97 - len(str(parent).encode("utf-8")) - 1)
    nested = parent / ("x" * pad_len)
    nested.mkdir(mode=0o700)
    path = nested / "s"

    def fail_exdev(src, dst):
        raise OSError(errno.EXDEV, "Cross-device link")

    monkeypatch.setattr(module.os, "link", fail_exdev)
    with pytest.raises(ValueError, match="SOCKET_TMP_PATH_TOO_LONG"):
        PersonalModelController(path, FakeGuardian(), RELEASE)
    assert not path.exists()


def test_health_fast_path_answers_immediately_under_blocked_lane():
    guardian = FakeGuardian()
    scheduler = FairRequestScheduler(guardian, RELEASE, queue_limit_per_client=2)
    got, add = result_box()
    try:
        assert scheduler.submit(request("a", text="block"), add)
        assert guardian.entered.wait(2)
        assert scheduler.submit(request("b", text="queued"), add)
        health = request("c", operation=Operation.HEALTH)
        assert scheduler.submit(health, add)
        health_resp = next(r for r in got if r.request_id == health.request_id)
        assert health_resp.status is ResponseStatus.OK
        assert health_resp.lifecycle is LifecycleState.READY
        assert health_resp.result["active_client_id"] == "a"
        assert "b" in health_resp.result["queued_client_ids"]
    finally:
        guardian.release.set()
        scheduler.close()

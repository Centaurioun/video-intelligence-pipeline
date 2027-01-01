"""Generated desktop Bridge startup checks. No subprocess or model is started."""
from __future__ import annotations

import json
import threading

import pytest

from persistent_local_index.storage import WriterLock
from vip_fvs import bridge, personal_delivery as delivery, personal_library_management
from vip_fvs.personal_model_client import PersonalModelExecutionClient
from vip_fvs.personal_model_ipc import Operation


@pytest.fixture
def surface(tmp_path, monkeypatch):
    state, root = tmp_path / "state", tmp_path / "generated"
    state.mkdir(mode=0o700)
    root.mkdir()
    launches = []
    monkeypatch.setattr(delivery, "_launch_personal_owner", launches.append)

    def run(health, stdio, mode="desktop"):
        def exchange(self, operation, texts, *, timeout):
            assert operation == Operation.HEALTH and texts == ()
            return health()

        monkeypatch.setattr(PersonalModelExecutionClient, "_exchange", exchange)
        if mode == "desktop":
            monkeypatch.setattr(bridge, "run_stdio", stdio)
        else:
            monkeypatch.setattr(delivery, "_run_personal_mcp_surface", stdio)
        try:
            delivery.run_surface(mode, state, config=None, allowed=root)
        finally:
            assert launches == [state]
            with WriterLock(state / "startup.lock"), WriterLock(state / "attachments"):
                pass

    return root, run


def _request(server, operation, **arguments):
    return json.loads(server.handle_line(json.dumps({
        "protocol_version": 1, "request_id": operation,
        "operation": operation, "arguments": arguments,
    }).encode()))


def test_desktop_metadata_and_scope_checks_work_before_health_then_search_resumes(surface, monkeypatch):
    root, run = surface
    checking, ready = threading.Event(), threading.Event()
    searches = []

    def health():
        checking.set()
        return ready.wait(4)

    def search(_index, library_id, _jobs, _client, query, **kwargs):
        searches.append((library_id, query))
        return {"generation": "generated", "hits": []}

    def stdio(server):
        assert checking.wait(2)
        try:
            created = _request(server, "library_create", path=str(root))
            key = created["result"]["library_id"]
            assert _request(server, "library_list")["result"]["libraries"][0]["library_id"] == key
            assert _request(server, "library_status", library_id=key)["result"]["state"] == "IDLE"
            denied = _request(server, "library_search", library_id="lib_" + "a" * 32, query="x")
            assert denied["error_code"] == "LIBRARY_SCOPE_DENIED"
            invalid = _request(server, "library_search", library_id=key, query="")
            assert invalid["error_code"] == "LIBRARY_QUERY_INVALID"
            warming = _request(server, "library_search", library_id=key, query="sunset")
            assert warming["status"] == "UNAVAILABLE"
            assert warming["result"]["error_code"] == "MODEL_WARMING"
            assert not searches
        finally:
            ready.set()
        result = _request(server, "library_search", library_id=key, query="sunset")
        assert result["status"] == "OK"
        assert result["result"]["generation"] == "generated"
        assert searches == [(key, "sunset")]

    monkeypatch.setattr(personal_library_management, "search", search)
    run(health, stdio)


@pytest.mark.parametrize("failure,code", [
    (False, "OWNER_UNAVAILABLE"),
    (RuntimeError("private startup details"), "OWNER_START_FAILED"),
])
def test_failed_owner_keeps_metadata_but_refuses_search_and_fails_index_job(
    surface, monkeypatch, failure, code,
):
    root, run = surface
    attempted = []

    def health():
        if isinstance(failure, Exception):
            raise failure
        return failure

    def unexpected(*args, **kwargs):
        attempted.append(True)
        raise AssertionError("unexpected model access")

    def stdio(server):
        key = _request(server, "library_create", path=str(root))["result"]["library_id"]
        result = _request(server, "library_search", library_id=key, query="sunset")
        assert result["status"] == "UNAVAILABLE"
        assert result["result"]["error_code"] == code
        job = _request(server, "library_index", library_id=key)["result"]["job_id"]
        for thread in server._library_management.threads:
            thread.join(timeout=2)
        status = _request(server, "library_status", library_id=key)["result"]
        assert status["job_id"] == job
        assert status["state"] == "FAILED"
        assert status["error_code"] == code

    monkeypatch.setattr(delivery, "prepare_library", unexpected)
    monkeypatch.setattr(delivery, "live_index_execution", unexpected)
    monkeypatch.setattr(personal_library_management, "search", unexpected)
    run(health, stdio)
    assert not attempted


def test_warming_index_can_be_cancelled_without_waiting_for_owner(surface, monkeypatch):
    root, run = surface
    ready = threading.Event()
    prepared = []

    def stdio(server):
        try:
            key = _request(server, "library_create", path=str(root))["result"]["library_id"]
            job = _request(server, "library_index", library_id=key)["result"]["job_id"]
            warming = _request(server, "library_search", library_id=key, query="sunset")
            assert warming["result"]["error_code"] == "MODEL_WARMING"
            cancel = _request(server, "library_cancel", library_id=key, job_id=job)
            assert cancel["result"]["state"] == "CANCELLED"
            for thread in server._library_management.threads:
                thread.join(timeout=2)
                assert not thread.is_alive()
            assert _request(server, "library_status", library_id=key)["result"]["state"] == "CANCELLED"
        finally:
            ready.set()

    monkeypatch.setattr(delivery, "prepare_library", lambda *a, **kw: prepared.append(True))
    run(lambda: ready.wait(4), stdio)
    assert not prepared


def test_eof_waits_for_owner_health_before_closing_client(surface, monkeypatch):
    _, run = surface
    checking, eof = threading.Event(), threading.Event()
    events = []

    def health():
        checking.set()
        if eof.wait(4):
            events.append("health")
        return True

    def stdio(server):
        assert checking.wait(2)
        assert _request(server, "library_list")["status"] == "OK"
        eof.set()

    monkeypatch.setattr(PersonalModelExecutionClient, "close", lambda self: events.append("close"))
    run(health, stdio)
    assert events == ["health", "close"]


@pytest.mark.parametrize("healthy", [True, False])
def test_mcp_still_requires_successful_synchronous_startup(surface, healthy):
    _, run = surface
    calls = []

    def health():
        calls.append(threading.current_thread())
        return healthy

    def serve(*args, **kwargs):
        calls.append("mcp")

    if healthy:
        run(health, serve, mode="mcp")
        assert calls == [threading.current_thread(), "mcp"]
    else:
        with pytest.raises(RuntimeError, match="OWNER_UNAVAILABLE"):
            run(health, serve, mode="mcp")
        assert calls == [threading.current_thread()]


def test_desktop_rejects_untrusted_release_before_startup(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["personal_delivery", "desktop"])
    monkeypatch.setattr(delivery.os, "umask", lambda _: 0)
    monkeypatch.delenv("VIP_CP05_FIXTURE", raising=False)
    monkeypatch.setenv("VIP_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("VIP_RUNTIME_RELEASE_PATH", str(tmp_path / "untrusted"))
    monkeypatch.setattr(delivery, "run_surface", lambda *a, **kw: pytest.fail("untrusted startup"))
    with pytest.raises(ValueError, match="PRIVATE_RELEASE_REQUIRED"):
        delivery.main()
    assert not (tmp_path / "personal").exists()

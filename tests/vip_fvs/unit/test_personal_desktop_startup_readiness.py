"""Unit tests for decoupled desktop startup readiness in personal_delivery."""
from __future__ import annotations

import json
from pathlib import Path
import threading
import time
import pytest

from persistent_local_index.storage import WriterLock
import vip_fvs.bridge as bridge_mod
import vip_fvs.personal_delivery as delivery_mod
import vip_fvs.personal_library_management as mgmt_mod
import vip_fvs.personal_model_client as client_mod


class _FakeModelClient:
    def __init__(self, *_a, **_kw) -> None:
        self.closed = False

    def _exchange(self, *_a, **_kw) -> bool:
        return True

    def close(self) -> None:
        self.closed = True


def _send_bridge_request(server, req_id: str, op: str, args: dict) -> dict:
    line = json.dumps({
        "protocol_version": 1,
        "request_id": req_id,
        "operation": op,
        "arguments": args,
    }).encode("utf-8") + b"\n"
    return json.loads(server.handle_line(line))


def test_run_surface_desktop_serves_metadata_while_owner_warming_and_gates_search(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    owner_entered = threading.Event()
    allow_owner_finish = threading.Event()
    owner_finished = threading.Event()

    def _blocking_ensure_owner(*_a, **_kw) -> None:
        owner_entered.set()
        assert allow_owner_finish.wait(timeout=5.0)
        owner_finished.set()

    def _fake_search(*_a, **_kw):
        return {"generation": "gen-ready", "hits": []}

    responses: list[dict] = []

    def _drive_stdio(server) -> None:
        assert owner_entered.wait(timeout=2.0)
        server._library_management._search_warm_wait_seconds = 0.02

        t0 = time.monotonic()
        create_res = _send_bridge_request(server, "req-create", "library_create", {"path": str(media)})
        lib_id = create_res["result"]["library_id"]
        list_res = _send_bridge_request(server, "req-list", "library_list", {})
        status_res = _send_bridge_request(server, "req-status", "library_status", {"library_id": lib_id})
        elapsed = time.monotonic() - t0
        assert elapsed < 2.0, f"metadata calls took {elapsed:.3f}s while owner warming"
        assert list_res["status"] == "OK"
        assert status_res["status"] == "OK"
        assert not allow_owner_finish.is_set()

        warming_search = _send_bridge_request(
            server,
            "req-search-warming",
            "library_search",
            {"library_id": lib_id, "query": "sunset", "top_k": 5},
        )
        assert warming_search["status"] == "UNAVAILABLE"
        assert warming_search["result"]["error_code"] == "MODEL_WARMING"

        allow_owner_finish.set()
        assert owner_finished.wait(timeout=2.0)
        # Wait briefly for readiness transition after ensure_owner returns.
        assert server._library_management._owner_readiness.wait_ready(timeout=2.0) == "READY"

        ready_search = _send_bridge_request(
            server,
            "req-search-ready",
            "library_search",
            {"library_id": lib_id, "query": "sunset", "top_k": 5},
        )
        assert ready_search["status"] == "OK"
        assert ready_search["result"]["generation"] == "gen-ready"
        responses.extend([create_res, list_res, status_res, warming_search, ready_search])

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeModelClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _blocking_ensure_owner)
    monkeypatch.setattr(mgmt_mod, "search", _fake_search)
    monkeypatch.setattr(bridge_mod, "run_stdio", _drive_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=media)

    assert len(responses) == 5
    with WriterLock(state / "startup.lock"), WriterLock(state / "attachments"):
        pass


def test_run_surface_desktop_reports_owner_failure_and_gates_index_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    def _failing_ensure_owner(*_a, **_kw) -> None:
        raise RuntimeError("OWNER_START_FAILED")

    live_called = False

    def _unexpected_live(*_a, **_kw):
        nonlocal live_called
        live_called = True
        raise AssertionError("live_index_execution must not run when owner failed")

    def _drive_stdio(server) -> None:
        service = server._library_management
        assert service._owner_readiness.wait_ready(timeout=2.0) == "FAILED"
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        assert service.desktop("library_list", {})["status"] == "OK"

        search_res = service.desktop(
            "library_search", {"library_id": lib_id, "query": "ocean", "top_k": 5},
        )
        assert search_res == {"status": "UNAVAILABLE", "error_code": "OWNER_START_FAILED"}

        job = service.jobs.create_job(lib_id, unit_ids=("unit-1",))
        ok = service._run_live_index_execution(
            service.jobs, job.job_id, (None, None, None, None, (), None),
        )
        assert ok is False
        failed_job = service.jobs.get(job.job_id)
        assert failed_job.state == "FAILED"
        assert failed_job.error_code == "OWNER_START_FAILED"

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeModelClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _failing_ensure_owner)
    monkeypatch.setattr(delivery_mod, "live_index_execution", _unexpected_live)
    monkeypatch.setattr(bridge_mod, "run_stdio", _drive_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=media)
    assert live_called is False


def test_run_surface_desktop_close_while_owner_warming_releases_locks_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    owner_finished = threading.Event()

    def _slow_ensure_owner(owner_state, *_a, **_kw) -> None:
        with WriterLock.blocking_exclusive(owner_state / "startup.lock"):
            time.sleep(0.15)
        owner_finished.set()

    def _quick_eof_stdio(server) -> None:
        assert server._library_management.desktop("library_list", {})["status"] == "OK"

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeModelClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _slow_ensure_owner)
    monkeypatch.setattr(bridge_mod, "run_stdio", _quick_eof_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert owner_finished.is_set()
    with WriterLock(state / "startup.lock"), WriterLock(state / "attachments"):
        pass


def test_run_surface_mcp_keeps_synchronous_owner_startup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    events: list[str] = []

    class _TrackingClient(_FakeModelClient):
        def close(self) -> None:
            events.append("client_close")

    def _sync_ensure_owner(*_a, **_kw) -> None:
        events.append("ensure_owner")

    def _fake_mcp_surface(*_a, **_kw) -> None:
        events.append("mcp_surface")

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _TrackingClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _sync_ensure_owner)
    monkeypatch.setattr(delivery_mod, "_run_personal_mcp_surface", _fake_mcp_surface)

    delivery_mod.run_surface("mcp", state, config=None, allowed=None)
    assert events == ["ensure_owner", "mcp_surface", "client_close"]

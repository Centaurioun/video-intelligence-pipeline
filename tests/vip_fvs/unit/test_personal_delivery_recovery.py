"""Unit tests for VIP-RC02 Wave B P-B1 personal_delivery recovery & playback."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import socket
import threading
import pytest

from vip_fvs.personal_delivery import _probe_unix_socket, ensure_owner, resolve_playback
from vip_fvs.personal_library_inventory import InventoryRoot


def _bind_unix_socket(path: Path) -> socket.socket:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.bind(str(path))
    sock.listen(4)
    return sock


def test_ensure_owner_rejects_symlink_socket(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    target = tmp_path / "other.sock"
    sock = _bind_unix_socket(target)
    try:
        (state / "owner.sock").symlink_to(target)
        spawned = False

        def spawn():
            nonlocal spawned
            spawned = True

        with pytest.raises(RuntimeError, match="OWNER_SOCKET_INVALID"):
            ensure_owner(state, spawn, lambda: True, mps_lock_path=tmp_path / "mps.lock")
        assert not spawned
    finally:
        sock.close()


def test_ensure_owner_rejects_regular_file_socket(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "owner.sock").write_bytes(b"not-a-socket")
    with pytest.raises(RuntimeError, match="OWNER_SOCKET_INVALID"):
        ensure_owner(state, lambda: None, lambda: True, mps_lock_path=tmp_path / "mps.lock")


def test_ensure_owner_stale_socket_recovers_when_mps_lock_absent(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()  # Leaves stale socket path that returns ConnectionRefusedError

    spawned = []
    mps_lock = tmp_path / "absent-actual-pilot-mps.lock"
    assert not mps_lock.exists()

    ensure_owner(state, lambda: spawned.append(1), lambda: True, mps_lock_path=mps_lock)
    assert spawned == [1]
    assert not os.path.lexists(sock_path)


def test_ensure_owner_stale_socket_refuses_when_mps_lock_busy(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()

    mps_lock = tmp_path / "actual-pilot-mps.lock"
    mps_lock.write_bytes(b"")
    holder_fd = os.open(mps_lock, os.O_RDONLY)
    try:
        fcntl.flock(holder_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spawned = []
        with pytest.raises(RuntimeError, match="OWNER_ORPHAN_LOCK_BUSY"):
            ensure_owner(state, lambda: spawned.append(1), lambda: True, mps_lock_path=mps_lock)
        assert spawned == []
        assert os.path.lexists(sock_path)
    finally:
        fcntl.flock(holder_fd, fcntl.LOCK_UN)
        os.close(holder_fd)


def test_ensure_owner_stale_socket_fails_closed_on_symlink_mps_lock(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()

    real_lock = tmp_path / "real.lock"
    real_lock.write_bytes(b"")
    link_lock = tmp_path / "link.lock"
    link_lock.symlink_to(real_lock)

    with pytest.raises(RuntimeError, match="OWNER_ORPHAN_LOCK_INVALID"):
        ensure_owner(state, lambda: None, lambda: True, mps_lock_path=link_lock)
    assert os.path.lexists(sock_path)


def test_ensure_owner_simultaneous_startup_spawns_once(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    server_holder = []
    spawn_count = 0
    count_lock = threading.Lock()

    def spawn():
        nonlocal spawn_count
        with count_lock:
            spawn_count += 1
        server_holder.append(_bind_unix_socket(sock_path))

    errors = []

    def worker():
        try:
            ensure_owner(state, spawn, lambda: True, mps_lock_path=tmp_path / "mps.lock")
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == []
        assert spawn_count == 1
    finally:
        for s in server_holder:
            s.close()


def test_probe_unix_socket(tmp_path: Path) -> None:
    sock_path = tmp_path / "owner.sock"
    assert _probe_unix_socket(sock_path) is False
    sock = _bind_unix_socket(sock_path)
    try:
        assert _probe_unix_socket(sock_path) is True
    finally:
        sock.close()
    assert _probe_unix_socket(sock_path) is False


def test_resolve_playback_o1_hardlink_and_stage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import vip_fvs.personal_delivery as delivery_mod

    lib_root = tmp_path / "library"
    lib_root.mkdir()
    media = lib_root / "clip.mp4"
    payload = b"fake-video-bytes"
    media.write_bytes(payload)
    # Create a hardlink so st_nlink == 2 on user media (must be allowed!)
    hardlink = tmp_path / "clip_hardlink.mp4"
    os.link(media, hardlink)
    assert media.stat().st_nlink == 2

    sha256 = hashlib.sha256(payload).hexdigest()
    stage_dir = tmp_path / "stage"
    stage_dir.mkdir(mode=0o700)

    probe_out = json.dumps({
        "streams": [{
            "index": 0,
            "time_base": "1/1000",
            "start_pts": 0,
            "duration_ts": 5000,
        }]
    }).encode()

    seen_cmd = []

    def fake_check_output(cmd, timeout=15):
        seen_cmd.append(cmd)
        return probe_out

    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")
    monkeypatch.setattr("subprocess.check_output", fake_check_output)
    monkeypatch.setattr(
        delivery_mod, "scan_inventory",
        lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("scan_inventory must not be called")),
    )

    root = InventoryRoot.create(lib_root, "lib_" + "a" * 32)
    window = {
        "relative_path": "clip.mp4",
        "source_sha256": sha256,
        "stream_index": 0,
        "start_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    res = resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert res == {
        "status": "OK",
        "source_path": str(media),
        "source_pts": 1000,
        "stream_start_pts": 0,
        "relative_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    assert len(seen_cmd) == 1
    assert str(stage_dir) in seen_cmd[0][-1]


def test_resolve_playback_refuses_symlink(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lib_root = tmp_path / "library"
    lib_root.mkdir()
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"outside")
    link = lib_root / "clip.mp4"
    link.symlink_to(outside)

    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")
    root = InventoryRoot.create(lib_root, "lib_" + "b" * 32)
    window = {
        "relative_path": "clip.mp4",
        "stream_index": 0,
        "start_pts": 0,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    with pytest.raises(OSError):
        resolve_playback(root, "occ_1", "rev_1", window)


# ---------------------------------------------------------------------------
# Stage A — Defect A1: Lifecycle & Shutdown Regression Tests
# ---------------------------------------------------------------------------


def test_personal_collection_workspace_close_idempotent_and_ownership(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs.collections import CollectionStore
    from vip_fvs.personal_delivery import (
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )

    service_closed = False

    def _forbid_service_close() -> None:
        nonlocal service_closed
        service_closed = True

    fake_service = SimpleNamespace(close=_forbid_service_close)
    verifier = DeliveryWindowReferenceVerifier(fake_service)

    # owns_store=True (default): close() closes store and is idempotent; never closes service
    store_owned = CollectionStore(tmp_path / "owned.sqlite3", window_reference_verifier=verifier)
    ws_owned = PersonalCollectionWorkspace(store_owned, fake_service, verifier)
    assert ws_owned.collections is store_owned
    ws_owned.close()
    ws_owned.close()  # idempotent
    assert not service_closed
    with pytest.raises(Exception):
        store_owned.list_collections()

    # owns_store=False: close() does not close borrowed store
    store_borrowed = CollectionStore(tmp_path / "borrowed.sqlite3", window_reference_verifier=verifier)
    try:
        ws_borrowed = PersonalCollectionWorkspace(
            store_borrowed, fake_service, verifier, owns_store=False
        )
        ws_borrowed.close()
        ws_borrowed.close()
        assert store_borrowed.list_collections() == ()
    finally:
        store_borrowed.close()


def test_bridge_server_close_with_personal_collection_workspace(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.collections import CollectionStore
    from vip_fvs.personal_delivery import (
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    fake_service = SimpleNamespace(operations=frozenset())
    verifier = DeliveryWindowReferenceVerifier(fake_service)
    store = CollectionStore(tmp_path / "bridge_close.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, fake_service, verifier)
    preview_service = PersonalPreviewService(tmp_path)
    server = BridgeServer(
        object(),
        library_management=fake_service,
        personal_workspace=workspace,
        personal_preview_service=preview_service,
    )
    # Must close cleanly without AttributeError and close the owned CollectionStore
    server.close()
    server.close()
    with pytest.raises(Exception):
        store.list_collections()


def test_run_surface_desktop_clean_shutdown_on_eof_and_joins_threads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.collections as collections_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            self.closed = False

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            self.closed = True

    close_calls: list[str] = []
    real_store_cls = collections_mod.CollectionStore

    class _TrackingStore(real_store_cls):
        def close(self) -> None:
            close_calls.append("close")
            super().close()

    worker_finished = threading.Event()

    def _fake_run_stdio(server) -> None:
        # Simulate an active background indexing thread still running at EOF
        def _bg() -> None:
            time.sleep(0.05)
            worker_finished.set()

        t = threading.Thread(target=_bg)
        server._library_management.threads.append(t)
        t.start()
        return None  # EOF

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    monkeypatch.setattr(collections_mod, "CollectionStore", _TrackingStore)
    monkeypatch.setattr(bridge_mod, "run_stdio", _fake_run_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert len(close_calls) >= 1
    assert worker_finished.is_set(), "background indexing thread was not joined on shutdown"


def test_run_surface_desktop_partial_init_failure_closes_collection_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.collections as collections_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            pass

    store_closed = []
    real_store_cls = collections_mod.CollectionStore

    class _TrackingStore(real_store_cls):
        def close(self) -> None:
            store_closed.append(True)
            super().close()

    def _failing_bridge(*_a, **_kw):
        raise RuntimeError("BRIDGE_INIT_FAILED")

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    monkeypatch.setattr(collections_mod, "CollectionStore", _TrackingStore)
    monkeypatch.setattr(bridge_mod, "BridgeServer", _failing_bridge)

    with pytest.raises(RuntimeError, match="BRIDGE_INIT_FAILED"):
        delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert store_closed, "CollectionStore.close() must run on partial initialization failure"


def _capture_personal_mcp_handlers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> dict[str, object]:
    import vip_fvs.mcp_server as mcp_server_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            pass

    captured_handlers: dict[str, object] = {}

    def _capture_make_server(handlers, **_kw):
        captured_handlers.update(handlers)
        return object()

    async def _noop_serve(_server) -> None:
        return None

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    monkeypatch.setattr(mcp_server_mod, "_make_server", _capture_make_server)
    monkeypatch.setattr(mcp_server_mod, "_serve", _noop_serve)

    delivery_mod.run_surface("mcp", state, config=None, allowed=None)
    assert set(captured_handlers) == {"library_list", "library_status", "library_search"}
    return captured_handlers


def test_run_surface_mcp_returns_structured_error_envelopes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json
    import vip_fvs.mcp_server as mcp_server_mod
    import vip_fvs.personal_library_registry as registry_mod

    captured_handlers = _capture_personal_mcp_handlers(tmp_path, monkeypatch)
    valid_id = registry_mod.LibraryId.new().value

    content, is_err = mcp_server_mod._invoke_handler(
        captured_handlers["library_search"],
        {"library_id": valid_id, "query": "sunset"},
    )
    assert is_err is True
    assert json.loads(content[0].text) == {
        "status": "ERROR",
        "error_code": "LIBRARY_SCOPE_DENIED",
        "hits": [],
    }

    content, is_err = mcp_server_mod._invoke_handler(
        captured_handlers["library_status"],
        {"library_id": valid_id},
    )
    assert is_err is True
    payload = json.loads(content[0].text)
    assert payload == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    assert "hits" not in payload
    assert "candidates" not in payload


def test_run_surface_mcp_maps_domain_and_unhandled_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json
    import vip_fvs.mcp_server as mcp_server_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_library_registry as registry_mod

    captured_handlers = _capture_personal_mcp_handlers(tmp_path, monkeypatch)
    valid_id = registry_mod.LibraryId.new().value

    class _ErrorView:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def restore(self, _item) -> bool:
            return True

        def mcp_handlers(self, _ids):
            def _raise(exc):
                def _fn(**_args):
                    raise exc
                return _fn

            return {
                "library_list": _raise(ValueError("/private/secret/path")),
                "library_status": _raise(KeyError("LIBRARY_NOT_FOUND")),
                "library_search": _raise(ValueError("LIBRARY_QUERY_INVALID")),
            }

    monkeypatch.setattr(delivery_mod, "DeliveryService", _ErrorView)

    content, is_err = mcp_server_mod._invoke_handler(
        captured_handlers["library_status"], {"library_id": valid_id}
    )
    assert is_err is True
    assert json.loads(content[0].text) == {"status": "ERROR", "error_code": "LIBRARY_NOT_FOUND"}

    content, is_err = mcp_server_mod._invoke_handler(
        captured_handlers["library_search"], {"library_id": valid_id, "query": "   "}
    )
    assert is_err is True
    assert json.loads(content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_QUERY_INVALID", "hits": [],
    }

    content, is_err = mcp_server_mod._invoke_handler(captured_handlers["library_list"], {})
    assert is_err is True
    assert json.loads(content[0].text) == {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    assert "/private" not in content[0].text

    class _CrashingView(_ErrorView):
        def mcp_handlers(self, _ids):
            def _boom(**_args):
                raise RuntimeError("/private/crash")

            return {op: _boom for op in ("library_list", "library_status", "library_search")}

    monkeypatch.setattr(delivery_mod, "DeliveryService", _CrashingView)
    content, is_err = mcp_server_mod._invoke_handler(
        captured_handlers["library_search"], {"library_id": valid_id, "query": "sunset"}
    )
    assert is_err is True
    crash_payload = json.loads(content[0].text)
    assert crash_payload == {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    assert "candidates" not in crash_payload
    assert "/private" not in content[0].text


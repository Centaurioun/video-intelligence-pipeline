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

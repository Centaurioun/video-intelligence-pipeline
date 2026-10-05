import hashlib
import os
import stat
from pathlib import Path

import pytest

from vip_fvs import media_source


def _request(source: Path, *, payload: bytes | None = None, max_bytes: int = 1024):
    expected = payload if payload is not None else source.read_bytes()
    return dict(
        source_occurrence="source-occurrence-1",
        external_locator=source,
        expected_sha256=hashlib.sha256(expected).hexdigest(),
        attempt_id="attempt-1",
        max_bytes=max_bytes,
    )


def test_acquires_private_snapshot_with_explicit_permissions_and_cleans_own_paths(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"digest-bound bytes")
    source.chmod(0o640)
    original = (source.read_bytes(), source.stat().st_mode, source.stat().st_mtime_ns, source.stat().st_atime_ns)

    with media_source.acquire_media_source(**_request(source), temp_root=tmp_path) as capability:
        snapshot = capability._tool_input_path()
        assert snapshot.read_bytes() == original[0]
        assert stat.S_IMODE(snapshot.parent.stat().st_mode) == 0o700
        assert stat.S_IMODE(snapshot.stat().st_mode) == 0o600
        assert capability.verified_sha256 == hashlib.sha256(original[0]).hexdigest()
        assert capability.byte_count == len(original[0])

    assert not snapshot.exists()
    assert not snapshot.parent.exists()
    after = source.stat()
    assert (source.read_bytes(), after.st_mode, after.st_mtime_ns, after.st_atime_ns) == original


def test_short_positive_writes_are_completed_without_losing_digest_bytes(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    payload = b"partial writes must be retried" * 32
    source.write_bytes(payload)
    real_write = os.write

    def short_write(fd, data):
        return real_write(fd, data[:3])

    monkeypatch.setattr(media_source.os, "write", short_write)
    with media_source.acquire_media_source(**_request(source), temp_root=tmp_path) as capability:
        assert capability._tool_input_path().read_bytes() == payload
        assert capability.byte_count == len(payload)


def test_wrong_expected_digest_fails_without_publishing_capability_or_leaking_private_files(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"actual")
    request = _request(source)
    request["expected_sha256"] = "0" * 64

    with pytest.raises(media_source.MediaSourceError, match="DIGEST_MISMATCH"):
        media_source.acquire_media_source(**request, temp_root=tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin"]


def test_unreadable_source_fails_without_capability(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    real_open = media_source._open_source

    def unreadable(path):
        raise PermissionError("injected unreadable source")

    monkeypatch.setattr(media_source, "_open_source", unreadable)
    with pytest.raises(media_source.MediaSourceError, match="SOURCE_UNREADABLE"):
        media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    monkeypatch.setattr(media_source, "_open_source", real_open)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin"]


def test_symlink_and_non_regular_sources_are_rejected(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    symlink = tmp_path / "link.bin"
    symlink.symlink_to(source)
    with pytest.raises(media_source.MediaSourceError, match="SOURCE_NOT_REGULAR"):
        media_source.acquire_media_source(**_request(symlink), temp_root=tmp_path)
    with pytest.raises(media_source.MediaSourceError, match="SOURCE_NOT_REGULAR"):
        media_source.acquire_media_source(**_request(tmp_path, payload=b"directory"), temp_root=tmp_path)
    assert source.read_bytes() == b"source"


def test_over_limit_source_is_rejected_during_bounded_copy(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"12345")
    with pytest.raises(media_source.MediaSourceError, match="BYTE_LIMIT_EXCEEDED"):
        media_source.acquire_media_source(**_request(source, max_bytes=4), temp_root=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin"]


def test_zero_length_injected_write_fails_closed_and_cleans_private_paths(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"write failure")
    monkeypatch.setattr(media_source.os, "write", lambda fd, chunk: 0)
    with pytest.raises(media_source.MediaSourceError, match="SNAPSHOT_WRITE_FAILED"):
        media_source.acquire_media_source(**_request(source, max_bytes=300_000), temp_root=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin"]


def test_truncated_snapshot_is_detected_by_independent_reopen_rehash(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"snapshot that should not be truncated")
    original = media_source._copy_bounded

    def truncate_after_copy(src_fd, dst_fd, max_bytes):
        result = original(src_fd, dst_fd, max_bytes)
        os.ftruncate(dst_fd, 1)
        return result

    monkeypatch.setattr(media_source, "_copy_bounded", truncate_after_copy)
    with pytest.raises(media_source.MediaSourceError, match="SNAPSHOT_REHASH_MISMATCH"):
        media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin"]


def test_source_replacement_during_copy_is_rejected_and_replacement_is_preserved(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"original source payload")
    replacement = tmp_path / "replacement.bin"
    replacement.write_bytes(b"replacement payload")
    original = media_source._copy_bounded

    def replace_after_copy(src_fd, dst_fd, max_bytes):
        result = original(src_fd, dst_fd, max_bytes)
        replacement.replace(source)
        return result

    monkeypatch.setattr(media_source, "_copy_bounded", replace_after_copy)
    with pytest.raises(media_source.MediaSourceError, match="SOURCE_CHANGED_DURING_COPY"):
        media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    assert source.read_bytes() == b"replacement payload"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["source.bin", "source.bin"][:1]


def test_in_place_source_mutation_during_copy_is_rejected(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"x" * 200_000)
    original = media_source._copy_bounded

    def mutate_after_copy(src_fd, dst_fd, max_bytes):
        result = original(src_fd, dst_fd, max_bytes)
        with source.open("r+b") as stream:
            stream.seek(0)
            stream.write(b"y")
            stream.flush()
            os.fsync(stream.fileno())
        return result

    monkeypatch.setattr(media_source, "_copy_bounded", mutate_after_copy)
    with pytest.raises(media_source.MediaSourceError, match="SOURCE_CHANGED_DURING_COPY"):
        media_source.acquire_media_source(**_request(source, max_bytes=300_000), temp_root=tmp_path)


def test_source_replacement_after_acquisition_does_not_change_capability_bytes(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"verified original")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    with lease as capability:
        source.unlink()
        source.write_bytes(b"replacement bytes")
        assert capability._tool_input_path().read_bytes() == b"verified original"


def test_capability_is_not_forgeable_or_mutable_by_field_assignment(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"immutable fields")
    with media_source.acquire_media_source(**_request(source), temp_root=tmp_path) as capability:
        with pytest.raises(TypeError):
            media_source.MediaSourceCapability(
                source_occurrence="x", attempt_id="y", acquisition_id="z",
                expected_sha256="0" * 64, verified_sha256="0" * 64,
                byte_count=0, path=Path("/tmp/fake"),
            )
        with pytest.raises(AttributeError, match="immutable"):
            capability._path = Path("/tmp/fake")


def test_no_module_mint_token_or_uninitialized_instance_can_create_tool_authority(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"factory-only authority")
    assert not hasattr(media_source, "_MINT_TOKEN")
    blank = object.__new__(media_source.MediaSourceCapability)
    with pytest.raises(media_source.MediaSourceError, match="CAPABILITY_EXPIRED"):
        blank._require_live()


def test_distinct_attempts_receive_independent_snapshots_and_cleanup(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"one source, two isolated attempts")
    first = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    second_request = _request(source)
    second_request["attempt_id"] = "attempt-2"
    second = media_source.acquire_media_source(**second_request, temp_root=tmp_path)
    with first as first_cap, second as second_cap:
        first_path = first_cap._tool_input_path()
        second_path = second_cap._tool_input_path()
        assert first_path != second_path
        assert first_cap.acquisition_id != second_cap.acquisition_id
        first.close()
        assert not first_path.exists()
        assert second_path.exists()


def test_cleanup_failure_is_reported_to_lease_owner(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"cleanup should not silently fail")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()
    real_unlink = Path.unlink

    def deny_snapshot_remove(path, *args, **kwargs):
        if path.name == "source.snapshot":
            raise PermissionError("injected cleanup denial")
        return real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", deny_snapshot_remove)
    with pytest.raises(media_source.MediaSourceError, match="CLEANUP_FAILED"):
        lease.close()
    with pytest.raises(media_source.MediaSourceError, match="CAPABILITY_EXPIRED"):
        cap.verify_snapshot()


def test_acquisition_failure_preserves_primary_error_and_notes_cleanup_failure(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"preserve acquisition failure")

    def fail_copy(*args, **kwargs):
        raise media_source.MediaSourceError("INJECTED_COPY_FAILURE")

    def fail_unlink(self, *args, **kwargs):
        if self.name == "source.snapshot":
            raise PermissionError("injected cleanup denial")
        return original_unlink(self, *args, **kwargs)

    original_unlink = Path.unlink
    monkeypatch.setattr(media_source, "_copy_bounded", fail_copy)
    monkeypatch.setattr(Path, "unlink", fail_unlink)
    with pytest.raises(media_source.MediaSourceError, match="INJECTED_COPY_FAILURE") as caught:
        media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    assert any("CLEANUP_FAILED" in note for note in getattr(caught.value, "__notes__", []))


def test_private_snapshot_corruption_is_detected_before_tool_use(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"verified snapshot")
    with media_source.acquire_media_source(**_request(source), temp_root=tmp_path) as capability:
        path = capability._tool_input_path()
        path.chmod(0o600)
        path.write_bytes(b"corrupted snapshot")
        with pytest.raises(media_source.MediaSourceError, match="SNAPSHOT_CORRUPTED"):
            capability.verify_snapshot()


def test_lease_close_blocks_until_in_flight_use_completes(tmp_path):
    import threading
    source = tmp_path / "source.bin"
    source.write_bytes(b"concurrent lease test payload")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()
    snapshot = cap._tool_input_path()

    in_use_entered = threading.Event()
    allow_use_finish = threading.Event()
    use_finished = threading.Event()
    close_finished = threading.Event()

    def run_worker():
        with cap._use_guard():
            in_use_entered.set()
            assert snapshot.exists()
            allow_use_finish.wait()
            # verify snapshot still exists before leaving
            assert snapshot.exists()
        use_finished.set()

    def close_worker():
        lease.close()
        close_finished.set()

    t_run = threading.Thread(target=run_worker)
    t_run.start()
    assert in_use_entered.wait(timeout=5.0)

    t_close = threading.Thread(target=close_worker)
    t_close.start()

    # While in-flight use is still running, close must not have finished and snapshot must still exist
    assert not close_finished.is_set()
    assert snapshot.exists()

    # Now let in-flight use finish
    allow_use_finish.set()
    t_run.join(timeout=5.0)
    assert not t_run.is_alive()
    assert use_finished.is_set()

    # Now close should finish and snapshot should be deleted
    t_close.join(timeout=5.0)
    assert not t_close.is_alive()
    assert close_finished.is_set()
    assert not snapshot.exists()
    assert not snapshot.parent.exists()


def test_lease_close_before_use_rejects_new_use(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"reject after close")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()
    lease.close()

    with pytest.raises(media_source.MediaSourceError, match="CAPABILITY_EXPIRED"):
        with cap._use_guard():
            pass


def test_new_use_attempt_while_closing_is_rejected(tmp_path):
    import threading
    source = tmp_path / "source.bin"
    source.write_bytes(b"reject while closing")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()

    in_use_entered = threading.Event()
    allow_use_finish = threading.Event()
    closing_started = threading.Event()
    second_use_result = []

    def first_worker():
        with cap._use_guard():
            in_use_entered.set()
            allow_use_finish.wait()

    def close_worker():
        closing_started.set()
        lease.close()

    def second_worker():
        closing_started.wait()
        try:
            with cap._use_guard():
                second_use_result.append("entered")
        except media_source.MediaSourceError as exc:
            second_use_result.append(exc.code)

    t1 = threading.Thread(target=first_worker)
    t1.start()
    assert in_use_entered.wait(timeout=5.0)

    t_close = threading.Thread(target=close_worker)
    t_close.start()
    assert closing_started.wait(timeout=5.0)

    t2 = threading.Thread(target=second_worker)
    t2.start()
    t2.join(timeout=5.0)
    assert not t2.is_alive()
    assert second_use_result == ["CAPABILITY_EXPIRED"]

    allow_use_finish.set()
    t1.join(timeout=5.0)
    t_close.join(timeout=5.0)


def test_multiple_concurrent_uses_keep_snapshot_until_all_complete(tmp_path):
    import threading
    source = tmp_path / "source.bin"
    source.write_bytes(b"multi use payload")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()
    snapshot = cap._tool_input_path()

    u1_in = threading.Event()
    u2_in = threading.Event()
    allow_u1 = threading.Event()
    allow_u2 = threading.Event()
    u1_done = threading.Event()
    u2_done = threading.Event()
    close_done = threading.Event()

    def u1_worker():
        with cap._use_guard():
            u1_in.set()
            allow_u1.wait()
        u1_done.set()

    def u2_worker():
        with cap._use_guard():
            u2_in.set()
            allow_u2.wait()
        u2_done.set()

    def close_worker():
        lease.close()
        close_done.set()

    t1 = threading.Thread(target=u1_worker)
    t2 = threading.Thread(target=u2_worker)
    t1.start()
    t2.start()
    assert u1_in.wait(timeout=5.0)
    assert u2_in.wait(timeout=5.0)

    t_close = threading.Thread(target=close_worker)
    t_close.start()

    # Finish u1 only
    allow_u1.set()
    t1.join(timeout=5.0)
    assert u1_done.is_set()

    # Close must still be waiting because u2 is in-flight; snapshot intact
    assert not close_done.is_set()
    assert snapshot.exists()

    # Finish u2
    allow_u2.set()
    t2.join(timeout=5.0)
    assert u2_done.is_set()

    t_close.join(timeout=5.0)
    assert close_done.is_set()
    assert not snapshot.exists()


def test_exception_in_use_guard_releases_active_use_and_allows_close(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"exception test")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()
    snapshot = cap._tool_input_path()

    with pytest.raises(ValueError, match="simulated failure"):
        with cap._use_guard():
            raise ValueError("simulated failure")

    # close should succeed immediately and cleanup
    lease.close()
    assert not snapshot.exists()



def test_double_close_is_idempotent_and_cleans_up_once(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"double close test")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    lease.__enter__()

    cleanup_count = 0
    real_cleanup = media_source._cleanup_paths

    def counting_cleanup(*args, **kwargs):
        nonlocal cleanup_count
        cleanup_count += 1
        return real_cleanup(*args, **kwargs)

    monkeypatch.setattr(media_source, "_cleanup_paths", counting_cleanup)
    lease.close()
    assert cleanup_count == 1

    # Second close does not re-clean or fail
    lease.close()
    assert cleanup_count == 1


def test_concurrent_double_close_from_multiple_threads(tmp_path, monkeypatch):
    import threading
    source = tmp_path / "source.bin"
    source.write_bytes(b"concurrent double close")
    lease = media_source.acquire_media_source(**_request(source), temp_root=tmp_path)
    cap = lease.__enter__()

    cleanup_count = 0
    real_cleanup = media_source._cleanup_paths

    def counting_cleanup(*args, **kwargs):
        nonlocal cleanup_count
        cleanup_count += 1
        return real_cleanup(*args, **kwargs)

    monkeypatch.setattr(media_source, "_cleanup_paths", counting_cleanup)

    in_use = threading.Event()
    allow_finish = threading.Event()

    def tool_worker():
        with cap._use_guard():
            in_use.set()
            allow_finish.wait()

    t_tool = threading.Thread(target=tool_worker)
    t_tool.start()
    assert in_use.wait(timeout=5.0)

    # Spawn two concurrent close workers while tool is in-flight
    c1_done = threading.Event()
    c2_done = threading.Event()

    def c1_worker():
        lease.close()
        c1_done.set()

    def c2_worker():
        lease.close()
        c2_done.set()

    t_c1 = threading.Thread(target=c1_worker)
    t_c2 = threading.Thread(target=c2_worker)
    t_c1.start()
    t_c2.start()

    # Neither close should finish yet
    assert not c1_done.is_set()
    assert not c2_done.is_set()

    # Finish tool use
    allow_finish.set()
    t_tool.join(timeout=5.0)
    t_c1.join(timeout=5.0)
    t_c2.join(timeout=5.0)

    assert c1_done.is_set()
    assert c2_done.is_set()
    assert cleanup_count == 1

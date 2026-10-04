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
